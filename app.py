import tkinter as tk
import user_interface.theme as theme
import networking.host_client as host_client
import networking.agent_client as agent_client

MENU_GEOMETRY = '480x320'
ROOM_GEOMETRY = '1280x720'


def expand_window(root):
    root.geometry(ROOM_GEOMETRY)
    root.update()


def build_layout(root):
    header = theme.frame(root, height=64)
    header.pack(side=tk.TOP, fill=tk.X)

    theme.label(header, 'Remote Desktop', size=15, weight='bold').pack(
        side=tk.LEFT, padx=20)

    code_box = theme.frame(header)
    code_box.pack(side=tk.RIGHT, padx=20)

    bottom_controls = theme.frame(root, bg=theme.BG)
    bottom_controls.pack(side=tk.BOTTOM, fill=tk.X)

    content = theme.frame(root, bg=theme.BG)
    content.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
    return code_box, bottom_controls, content


def host_room(root, menu, bottom_controls, code_box, content):
    menu.destroy()
    expand_window(root)
    code = host_client.start_host()
    host_client.show_room_code(code_box, code)
    host_client.show_host_controls(root, bottom_controls)
    root.update_idletasks()
    root.player = host_client.add_preview(content, 'Live preview',
                                          host_client.preview_frames,
                                          show_share_status=True, show_fps=True,
                                          show_users=True, show_input_log=True)


def join_room(root, menu, bottom_controls, content):
    menu.destroy()

    prompt = theme.card(content, padx=28, pady=24)
    prompt.place(relx=0.5, rely=0.5, anchor='center')
    theme.label(prompt, 'Join a room', size=16, weight='bold').pack(pady=(0, 4))
    theme.label(prompt, 'Enter the room code', size=10,
                color=theme.MUTED).pack(pady=(0, 16))
    code_entry = theme.entry(prompt)
    code_entry.pack(pady=(0, 8), ipady=6)
    error_label = theme.label(prompt, '', size=10, color=theme.ERROR)
    error_label.pack(pady=(0, 12))

    def join():
        code = code_entry.get().strip().upper()
        error_label.configure(text='')
        if not code:
            error_label.configure(text='ERR_EMPTY_CODE')
            return
        agent_client.start_agent(root, code)
        if agent_client.last_error:
            error_label.configure(text=agent_client.last_error)
            return
        prompt.destroy()
        expand_window(root)
        agent_client.show_agent_controls(root, bottom_controls)
        root.update_idletasks()
        root.player = agent_client.add_preview(content, 'Remote screen',
                                               agent_client.complete_frames)
        agent_client.bind_input(root)

    theme.button(prompt, 'Join', join, primary=True).pack()
    code_entry.focus_set()


def show_menu(root, bottom_controls, content, code_box):
    menu = theme.card(content, padx=40, pady=32)
    menu.place(relx=0.5, rely=0.5, anchor='center')
    theme.label(menu, 'Remote Desktop', size=22, weight='bold').pack(pady=(0, 6))
    theme.label(menu, 'Host a screen or join a room',
                color=theme.MUTED).pack(pady=(0, 24))
    theme.button(menu, 'Host a room',
                 lambda: host_room(root, menu, bottom_controls, code_box, content),
                 primary=True).pack(pady=6)
    theme.button(menu, 'Join a room',
                 lambda: join_room(root, menu, bottom_controls, content)).pack(pady=6)


def main():
    root = tk.Tk()
    root.geometry(MENU_GEOMETRY)
    root.resizable(False, False)
    theme.style_window(root)
    code_box, bottom_controls, content = build_layout(root)
    show_menu(root, bottom_controls, content, code_box)
    root.mainloop()


if __name__ == '__main__':
    main()
