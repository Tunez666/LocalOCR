from pathlib import Path
import ctypes as ct
from ctypes import wintypes as wt
import tkinter as tk
from tkinter import ttk
from PIL import ImageGrab, ImageOps, ImageTk
from engine import SMART, CODE, NUMERIC, MODES, recognize, read

def main():
    import sys
    import native
    from tkinter import messagebox
    if native.already_running():
        return
    user = ct.windll.user32
    user.SetProcessDpiAwarenessContext(-4)
    root = tk.Tk()
    root.withdraw()
    root.title('LocalOCR')
    root.iconbitmap(default=str(native.ICON))
    bg, ink, soft, leaf = '#faf9f5','#233d36','#586962','#365e55'
    root.configure(bg=bg)
    root.option_add('*Font','{Segoe UI} 10')
    root.option_add('*TCombobox*Listbox.font','Consolas 14')
    style = ttk.Style()
    style.theme_use('clam')
    style.configure('TCombobox',padding=8,fieldbackground='white',foreground=ink,
                    arrowsize=15,arrowcolor=leaf,bordercolor='#ccd4ce',lightcolor='white',darkcolor='white')
    style.map('TCombobox',bordercolor=[('focus',leaf)])
    config = native.BASE/'preferences.txt'
    auto = tk.BooleanVar(value=not config.exists() or config.read_text().strip()!='manual')
    modefile = native.BASE/'mode.txt'
    saved = modefile.read_text().strip() if modefile.exists() else CODE
    mode = tk.StringVar(value=saved if saved in MODES else CODE)
    hints = {SMART:'Русский и английский текст с переносами строк.',
             CODE:'Логины, коды и хеши с сохранением регистра.',
             NUMERIC:'Телефоны, суммы и идентификаторы в одну строку.'}
    startup = tk.BooleanVar(value=native.startup()==native.COMMAND)
    note = tk.StringVar(value='Выдели одну строку с кодом или логином.')
    busy = quick = hidden = False
    photo = popup = None

    def preference():
        try:
            config.write_text('auto' if auto.get() else 'manual')
        except OSError:
            note.set('Выбор действует до закрытия программы.')

    def toggle_start():
        try:
            native.set_startup(startup.get())
        except OSError as e:
            startup.set(native.startup()==native.COMMAND)
            messagebox.showerror('Автозапуск',str(e),parent=root)

    def show():
        nonlocal busy
        busy = False
        root.deiconify()
        root.lift()
        root.focus_force()

    def hide():
        if tray.active:
            root.withdraw()
        else:
            root.iconify()

    def toast(text):
        nonlocal popup
        if popup and popup.winfo_exists():
            popup.destroy()
        popup = tk.Toplevel(root)
        popup.withdraw()
        popup.overrideredirect(True)
        popup.attributes('-topmost',True)
        tk.Label(popup,text=text,bg=leaf,fg='white',padx=19,pady=11).pack()
        popup.update_idletasks()
        x,y = root.winfo_pointerxy()
        x = max(user.GetSystemMetrics(76),min(x+12,user.GetSystemMetrics(76)+user.GetSystemMetrics(78)-popup.winfo_reqwidth()))
        y = max(user.GetSystemMetrics(77),y-popup.winfo_reqheight()-12)
        popup.geometry(f'+{x}+{y}')
        popup.update_idletasks()
        hwnd = int(popup.wm_frame(),16)
        user.SetWindowLongW(hwnd,-20,user.GetWindowLongW(hwnd,-20)|0x08000000)
        popup.deiconify()
        popup.after(1400,popup.destroy)

    def dispatch(action):
        if action=='quit':
            tray.close()
            root.destroy()
        elif not busy:
            if action in MODES:
                mode.set(action)
                change_mode()
                if root.state()!='normal':
                    toast(action)
            elif action=='open':
                show()
            else:
                capture(action=='quick' or (action=='hotkey' and auto.get()))

    def capture(fast=False):
        nonlocal busy,quick,hidden
        if busy:
            return
        if popup and popup.winfo_exists():
            popup.destroy()
        busy = True
        quick = fast
        hidden = root.state()!='normal'
        root.withdraw()
        root.after(160,overlay)

    def restore():
        nonlocal busy
        busy = False
        if not hidden:
            show()


    def overlay():
        win = tk.Toplevel(root)
        win.overrideredirect(True)
        win.attributes('-topmost',True,'-alpha',0.26)
        left,top,width,height = [user.GetSystemMetrics(i) for i in range(76,80)]
        win.geometry(f'{width}x{height}+{left}+{top}')
        canvas = tk.Canvas(win,bg='#182e28',cursor='crosshair',highlightthickness=0)
        canvas.pack(fill='both',expand=True)
        rect = canvas.create_rectangle(0,0,0,0,outline='white',width=3,fill='#d3e7d7')
        start = []
        def cancel(e):
            win.destroy()
            restore()
        def finish(e):
            if not start:
                return
            x,y = start
            x1,x2 = sorted((x,e.x_root))
            y1,y2 = sorted((y,e.y_root))
            win.destroy()
            if x2-x1 < 3 or y2-y1 < 5:
                restore()
            else:
                root.after(100,lambda: process((x1,y1,x2,y2)))
        canvas.bind('<ButtonPress-1>',lambda e:start.extend([e.x_root,e.y_root]))
        canvas.bind('<B1-Motion>',lambda e: start and canvas.coords(rect,start[0]-left,start[1]-top,e.x,e.y))
        canvas.bind('<ButtonRelease-1>',finish)
        win.bind('<Escape>',cancel)
        win.bind('<Button-3>',cancel)
        win.after_idle(win.focus_force)

    def process(box):
        editor.delete('1.0','end')
        result.set('')
        result['values'] = ()
        show_settings(False)
        try:
            image = ImageGrab.grab(bbox=box,all_screens=True)
            options = recognize(image,mode.get())
            if options:
                if mode.get()==SMART:
                    editor.insert('1.0',options[0])
                    note.set('Enter — новая строка. Ctrl + Enter — копировать.')
                else:
                    result['values'] = options
                    result.current(0)
                    note.set('Есть другие варианты в списке.' if len(options)>1 else
                             ('Проверь знаки и разделители.' if mode.get()==NUMERIC else 'Проверь похожие символы   O / 0   и   I / l / 1.'))
            else:
                note.set('Текст не распознан. Попробуй выделить область точнее.')
            display(image)
            if quick:
                ok = bool(options) and copy()
                restore()
                toast(('Скопировано  ·  есть варианты' if len(options)>1 else 'Скопировано') if ok else
                      ('Буфер занят' if options else 'Текст не распознан'))
                return
        except Exception as ex:
            note.set(str(ex)[:85])
        show()
        (editor if mode.get()==SMART else result).focus_set()
        draw_stage()

    def display(image):
        nonlocal source
        source=image
        draw_stage()

    def copy(event=None):
        text = editor.get('1.0','end-1c') if mode.get()==SMART else result.get()
        if not text:
            return False
        try:
            root.clipboard_clear()
            root.clipboard_append(text)
            note.set('Скопировано в буфер обмена.')
            return True
        except tk.TclError:
            note.set('Буфер занят. Попробуй ещё раз.')
            return False

    from skin import Skin, Action, BG, GREEN, INK, MUTED, MINT, LINE, WHITE
    from PIL import Image, ImageDraw
    skin = Skin(root)
    px = skin.px
    root.configure(bg=BG)
    def label(parent,text,size=13,color=MUTED,bold=False,background=BG):
        return tk.Label(parent,text=text,bg=background,fg=color,bd=0,padx=0,pady=0,
                        font=('Segoe UI Semibold' if bold else 'Segoe UI',-px(size)))
    def divider(parent):
        tk.Frame(parent,height=1,bg=LINE).pack(fill='x')
    def page(parent):
        return tk.Frame(parent,bg=BG)
    def switch(parent,var,callback):
        def toggle():
            var.set(not var.get())
            callback()
        control=Action(parent,skin,'','',42,toggle,'toggle')
        var.trace_add('write',lambda *_:control.update_state('active',var.get()))
        control.update_state('active',var.get())
        return control

    frame=tk.Frame(root,bg=BG,padx=px(26),pady=px(16))
    frame.pack(fill='both',expand=True)
    header=page(frame)
    header.pack(fill='x',pady=(0,px(12)))
    logo=ImageTk.PhotoImage(Image.open(native.ICON).resize((px(34),px(34)),Image.Resampling.LANCZOS))
    tk.Label(header,image=logo,bg=BG,bd=0).pack(side='left')
    label(header,'LocalOCR',22,INK,True).pack(side='left',padx=px(10))
    workspace=page(frame)
    settings=page(frame)
    def show_settings(opened):
        workspace.pack_forget()
        settings.pack_forget()
        (settings if opened else workspace).pack(fill='both',expand=True)
        prefs.title,prefs.symbol=('Назад','back') if opened else ('Настройки','tune')
        prefs.paint()
    prefs=Action(header,skin,'Настройки','tune',116,lambda:show_settings(not bool(settings.winfo_manager())))
    prefs.pack(side='right')
    workspace.pack(fill='both',expand=True)
    tabs=page(workspace)
    tabs.pack(fill='x')
    controls={}
    def choose(profile):
        if not busy and mode.get()!=profile:
            mode.set(profile)
            change_mode()
    for i,(name,icon) in enumerate(zip(MODES,('text','code','number'))):
        tabs.columnconfigure(i,weight=1,uniform='modes')
        item=Action(tabs,skin,name,icon,172,lambda n=name:choose(n),'tab')
        item.grid(row=0,column=i)
        controls[name]=item
    divider(workspace)

    stage=tk.Canvas(workspace,bg=BG,bd=0,highlightthickness=0,height=px(175),width=px(542))
    stage.pack(fill='both',expand=True,pady=(px(18),px(15)))
    illustration={m:ImageTk.PhotoImage(skin.illustration(m)) for m in MODES}
    source=None
    def draw_stage(event=None):
        nonlocal photo
        w,h=stage.winfo_width(),stage.winfo_height()
        if w<80 or h<100:
            return
        stage.delete('all')
        surface=Image.new('RGB',(w,h),BG)
        brush=ImageDraw.Draw(surface)
        brush.rounded_rectangle((0,0,w-1,h-1),px(15),MINT)
        step=px(17)
        for x in range(w//2%step+step,w-step,step):
            for y in range(px(15),h-px(11),step):
                brush.ellipse((x,y,x+px(1),y+px(1)),fill='#D2E3DA')
        stage.surface=ImageTk.PhotoImage(surface)
        stage.create_image(0,0,image=stage.surface,anchor='nw')
        if source is None:
            photo=illustration[mode.get()]
        else:
            img=ImageOps.contain(source,(w-px(44),max(1,h-px(110))),Image.Resampling.LANCZOS)
            photo=ImageTk.PhotoImage(img)
        stage.create_image(w//2,(h-px(68))//2,image=photo)
        stage.create_window(w//2,h-px(45),window=grab)
    grab=Action(stage,skin,'Выделить область','scan',290,lambda:capture(),'primary',MINT)
    stage.bind('<Configure>',draw_stage)
    stage.bind('<Button-1>',lambda e:capture())
    stage.configure(cursor='crosshair')
    head=page(workspace)
    head.pack(fill='x',pady=(0,px(6)))
    label(head,'Результат',16,INK,True).pack(side='left')
    copy_btn=Action(head,skin,'Копировать','copy',126,lambda:copy())
    copy_btn.pack(side='right')
    box=tk.Canvas(workspace,bd=0,highlightthickness=0,bg=BG,width=px(542))
    box.pack(fill='x')
    row=tk.Frame(box,bg=WHITE)
    row.place(x=px(12),y=px(8),relwidth=1,width=-px(24),relheight=1,height=-px(16))
    def edge(event=None):
        w,h=box.winfo_width(),box.winfo_height()
        if w<10 or h<10:
            return
        skin.tile(w/skin.scale,h/skin.scale,WHITE,10, GREEN if root.focus_get() in (result,editor) else '#CDD9D3')
        box.bg_image=ImageTk.PhotoImage(skin.finish())
        box.delete('edge')
        box.create_image(0,0,image=box.bg_image,anchor='nw',tags='edge')
    box.bind('<Configure>',edge)
    style.configure('TCombobox',padding=2,fieldbackground=WHITE,background=WHITE,foreground=INK,
                    borderwidth=0,bordercolor=WHITE,lightcolor=WHITE,darkcolor=WHITE,arrowcolor=GREEN)
    style.map('TCombobox',bordercolor=[('focus',WHITE)],background=[('active',MINT)])
    value=tk.StringVar()
    result=ttk.Combobox(row,font=('Consolas',-px(19)),width=22,textvariable=value)
    result.bind('<Return>',copy)
    from tkinter.scrolledtext import ScrolledText
    editor=ScrolledText(row,font=('Segoe UI',-px(15)),wrap='word',height=4,width=30,
                        padx=2,pady=0,bd=0,highlightthickness=0,undo=False,fg=INK)
    editor.bind('<Control-Return>',lambda e:(copy(),'break')[1])
    for field in (editor,result):
        for ev in ('<FocusIn>','<FocusOut>'):
            field.bind(ev,lambda e:root.after_idle(edge),add='+')
    hint=label(row,'',14,'#71817B',False,WHITE)
    hint.bind('<Button-1>',lambda e:(editor if mode.get()==SMART else result).focus_set())
    def refresh(event=None):
        smart=mode.get()==SMART
        text=editor.get('1.0','end-1c') if smart else value.get()
        if not text and root.focus_get() not in (editor,result):
            hint.configure(text={SMART:'Распознанный текст',CODE:'Код или идентификатор',NUMERIC:'Число или идентификатор'}[mode.get()])
            hint.place(x=px(4),rely=.5,anchor='w')
            hint.lift()
        else:
            hint.place_forget()
        kind='plain' if text else 'muted'
        if copy_btn.kind!=kind:
            copy_btn.update_state('kind',kind)
    editor.bind('<<Modified>>',lambda e:(editor.edit_modified(False),refresh()))
    value.trace_add('write',lambda *_:refresh())
    for field in (editor,result):
        for ev in ('<FocusIn>','<FocusOut>'):
            field.bind(ev,lambda e:root.after_idle(refresh),add='+')
    message=label(workspace,'',13)
    message.configure(textvariable=note,anchor='w',justify='left',wraplength=px(536))
    message.pack(fill='x',pady=(px(8),px(17)))
    divider(workspace)
    footer=page(workspace)
    footer.pack(fill='x',pady=(px(12),0))
    switch(footer,auto,preference).pack(side='left')
    label(footer,'Автокопирование',13,INK,True).pack(side='left',padx=(px(8),px(12)))
    label(footer,'Ctrl + Alt + T',13).pack(side='left')
    Action(footer,skin,'В трей','tray',89,hide).pack(side='right')

    divider(settings)
    label(settings,'Настройки',21,INK,True).pack(anchor='w',pady=px(20))
    for title,desc,var,fn in [
            ('Запуск с Windows','Открывать LocalOCR в трее при входе в систему',startup,toggle_start),
            ('Автокопирование','Ctrl + Alt + T копирует результат сразу после выделения',auto,preference)]:
        line=page(settings)
        line.pack(fill='x',pady=px(13))
        switch(line,var,fn).pack(side='right')
        label(line,title,15,INK,True).pack(anchor='w')
        label(line,desc).pack(anchor='w',pady=(px(3),0))
        divider(settings)
    label(settings,'Горячие клавиши',16,INK,True).pack(anchor='w',pady=(px(22),px(10)))
    for title,key in [('Выделить и проверить','Ctrl + Alt + R'),('Отменить выделение','Esc'),
                      ('Скопировать код или число','Enter'),('Скопировать текст','Ctrl + Enter')]:
        line=page(settings)
        line.pack(fill='x',pady=px(4))
        label(line,title,14).pack(side='left')
        label(line,key,14,INK,True).pack(side='right')
    label(settings,'Распознавание работает локально на этом компьютере.',13,GREEN).pack(anchor='w',pady=px(20))

    def change_mode(event=None,save=True):
        if busy:
            return
        smart=mode.get()==SMART
        for name,item in controls.items():
            item.update_state('active',mode.get()==name)
        editor.pack_forget()
        result.pack_forget()
        (editor if smart else result).pack(fill='both',expand=True)
        box.configure(height=px(114 if smart else 54))
        note.set(hints[mode.get()])
        if save:
            try:
                modefile.write_text(mode.get())
            except OSError:
                note.set('Режим выбран до выхода из программы.')
        refresh()
        draw_stage()
    change_mode(save=False)
    root.minsize(px(602),px(580))
    root.geometry(f'{px(622)}x{px(604)}')
    root.update_idletasks()

    tray = native.Tray(root,dispatch)
    tray.profiles = MODES
    tray.current_mode = mode.get
    root.protocol('WM_DELETE_WINDOW',lambda: hide() if tray.active else dispatch('quit'))
    root.bind('<Escape>',lambda e: (show_settings(False) if settings.winfo_manager() else hide()) if e.widget.winfo_toplevel()==root else None)
    if '--enable-startup' in sys.argv:
        startup.set(True)
        toggle_start()
    missing = [k for k,v in tray.keys.items() if not v]
    if missing:
        note.set('Не удалось назначить Ctrl + Alt + ' + ', '.join(missing))
    if '--tray' not in sys.argv or missing:
        show()
    root.mainloop()

if __name__ == '__main__':
    main()

