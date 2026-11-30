import tkinter as tk

BG = '#17171f'
SURFACE = '#232330'
SURFACE_ALT = '#303045'
SURFACE_HOVER = '#3c3c56'
BORDER = '#3a3a52'
PREVIEW_BG = '#000000'
TEXT = '#f2f2f8'
MUTED = '#a8a8bf'
ACCENT = '#6b8cff'
ACCENT_HOVER = '#819aff'
ERROR = '#ff6b6b'
FONT = 'Segoe UI'

def style_window(root):
    root.configure(bg=BG)
    root.option_add('*Background', BG)
    root.option_add('*Foreground', TEXT)
    root.option_add('*Font', (FONT, 11))

def frame(parent, bg=SURFACE, **kwargs):
    return tk.Frame(parent, bg=bg, **kwargs)

def card(parent, **kwargs):
    return tk.Frame(parent, bg=SURFACE, highlightthickness=1,
                    highlightbackground=BORDER, **kwargs)

def label(parent, text, size=11, weight='normal', color=TEXT, **kwargs):
    return tk.Label(parent, text=text, bg=SURFACE, fg=color,
                    font=(FONT, size, weight), **kwargs)

def entry(parent, **kwargs):
    width = kwargs.pop('width', 20)
    return tk.Entry(parent, width=width, bg=SURFACE_ALT, fg=TEXT,
                    insertbackground=TEXT, relief='flat', bd=0,
                    font=(FONT, 12), **kwargs)

def text(parent, **kwargs):
    return tk.Text(parent, bg=SURFACE_ALT, fg=TEXT, insertbackground=TEXT,
                   relief='flat', bd=0, font=(FONT, 10), wrap='word', **kwargs)

def button(parent, text, command, primary=False, danger=False, **kwargs):
    width = kwargs.pop('width', 20)
    pady = kwargs.pop('pady', 8)
    bg = ERROR if danger else ACCENT if primary else SURFACE_ALT
    hover = ERROR if danger else ACCENT_HOVER if primary else SURFACE_HOVER
    return tk.Button(
        parent,
        text=text,
        command=command,
        width=width,
        pady=pady,
        font=(FONT, 11, 'bold' if primary or danger else 'normal'),
        bg=bg,
        fg=TEXT,
        activebackground=hover,
        activeforeground=TEXT,
        relief='flat',
        bd=0,
        cursor='hand2',
        **kwargs,
    )
