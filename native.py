import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import sys
import winreg

BASE = Path(__file__).resolve().parent
ICON = BASE / 'localocr.ico'
RUN = r'Software\Microsoft\Windows\CurrentVersion\Run'
COMMAND = f'"{BASE / ".venv/Scripts/pythonw.exe"}" "{BASE / "localocr.py"}" --tray'
user = c.windll.user32
shell = c.windll.shell32
com = c.windll.comctl32
P = c.c_void_p
L = c.c_ssize_t
U = c.c_size_t
callback = c.WINFUNCTYPE(L, P, w.UINT, U, L, U, U)
RESTORE = user.RegisterWindowMessageW('LocalOCR.Open.8479')
RESTART = user.RegisterWindowMessageW('TaskbarCreated')
TRAY = 0x8051

def startup():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN) as key:
            return winreg.QueryValueEx(key, 'LocalOCR')[0]
    except FileNotFoundError:
        return None

def set_startup(enabled):
    existing = startup()
    if existing and existing != COMMAND:
        raise OSError('Имя LocalOCR уже занято в автозагрузке.')
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN) as key:
        if enabled:
            winreg.SetValueEx(key, 'LocalOCR', 0, winreg.REG_SZ, COMMAND)
        elif existing:
            winreg.DeleteValue(key, 'LocalOCR')

def already_running():
    kernel = c.windll.kernel32
    kernel.CreateMutexW.restype = P
    handle = kernel.CreateMutexW(None, False, r'Local\LocalOCR.8479')
    if handle and kernel.GetLastError() == 183:
        if '--tray' not in sys.argv:
            user.PostMessageW(0xffff, RESTORE, 0, 0)
        return True
    return False

class Notify(c.Structure):
    _fields_ = [('size',w.DWORD),('hwnd',P),('id',w.UINT),('flags',w.UINT),
                ('msg',w.UINT),('icon',P),('tip',c.c_wchar*128),
                ('state',w.DWORD),('mask',w.DWORD),('info',c.c_wchar*256),
                ('timeout',w.UINT),('title',c.c_wchar*64),('kind',w.DWORD),
                ('guid',c.c_byte*16),('balloon',P)]

com.DefSubclassProc.restype = L
com.DefSubclassProc.argtypes = [P,w.UINT,U,L]
user.LoadImageW.restype = P
user.CreatePopupMenu.restype = P

class Tray:
    def __init__(self, root, dispatch):
        self.root = root
        self.dispatch = dispatch
        user.CreateWindowExW.restype = P
        self.hwnd = P(user.CreateWindowExW(0,'STATIC','LocalOCR.Tray.8479',0,0,0,0,0,None,None,None,None))
        self.events = []
        self.running = True
        self.root.after(60,self.poll)
        self.proc = callback(self.receive)
        if not com.SetWindowSubclass(self.hwnd, self.proc, 1, 0):
            raise OSError('Не удалось подключить меню Windows')
        icon = user.LoadImageW(None, str(ICON), 1, 32, 32, 16)
        self.data = Notify(c.sizeof(Notify),self.hwnd,1,7,TRAY,icon,'LocalOCR  •  Открыть окно')
        self.active = False
        self.install()
        self.keys = {key: bool(user.RegisterHotKey(self.hwnd,i,0x4003,ord(key)))
                     for i,key in enumerate('TR',1)}

    def install(self):
        self.active = bool(shell.Shell_NotifyIconW(0,c.byref(self.data)))
        if not self.active:
            self.root.after(2500,self.retry)

    def retry(self):
        if self.root.state() == 'withdrawn':
            self.dispatch('open')
        self.install()

    def menu(self):
        menu = P(user.CreatePopupMenu())
        actions = ['open','quick','manual',*self.profiles,'quit']
        labels = ['Открыть LocalOCR','Быстрое копирование','Выделить и проверить',*self.profiles,'Выход']
        for i,text in enumerate(labels,1):
            if i in (4,len(labels)):
                user.AppendMenuW(menu,0x800,0,None)
            user.AppendMenuW(menu,8 if text==self.current_mode() else 0,i,text)
        pt = w.POINT()
        user.GetCursorPos(c.byref(pt))
        user.SetForegroundWindow(self.hwnd)
        choice = user.TrackPopupMenu(menu,0x102,pt.x,pt.y,0,self.hwnd,None)
        user.PostMessageW(self.hwnd,0,0,0)
        user.DestroyMenu(menu)
        if choice:
            self.dispatch(actions[choice-1])

    def poll(self):
        events,self.events = self.events,[]
        for action in events:
            if action == 'menu':
                self.menu()
            elif action == 'install':
                self.install()
            else:
                self.dispatch(action)
            if not self.running:
                return
        self.root.after(60,self.poll)

    def receive(self,hwnd,msg,a,b,*_):
        if msg == TRAY:
            if b == 0x202:
                self.events.append('open')
            elif b == 0x205:
                self.events.append('menu')
        elif msg == 0x312 and a in (1,2):
            self.events.append('hotkey' if a == 1 else 'manual')
        elif msg == RESTORE:
            self.events.append('open')
        elif msg == RESTART:
            self.events.append('install')
        else:
            return com.DefSubclassProc(hwnd,msg,a,b)
        return 0

    def close(self):
        self.running = False
        for i in (1,2):
            user.UnregisterHotKey(self.hwnd,i)
        shell.Shell_NotifyIconW(2,c.byref(self.data))
        com.RemoveWindowSubclass(self.hwnd,self.proc,1)
        user.DestroyWindow(self.hwnd)
        user.DestroyIcon(P(self.data.icon))

