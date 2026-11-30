import time
import tkinter as tk
from queue import Empty

import user_interface.theme as theme

class ServerUI:
    def __init__(self, root, server):
        self.root = root
        self.server = server
        self.selected_room = None
        self.room_buttons = {}
        self.clients_signature = None
        self.build()
        self.poll()

    def build(self):
        theme.style_window(self.root)
        self.root.title('Remote Desktop Server')
        self.root.geometry('900x600')
        self.root.resizable(False, False)

        header = theme.frame(self.root, height=56)
        header.pack(side=tk.TOP, fill=tk.X)
        theme.label(header, 'Server Monitor', size=15, weight='bold').pack(
            side=tk.LEFT, padx=20)
        theme.label(header, f"IP {self.server.ip_address}", size=10,
                    color=theme.MUTED).pack(side=tk.RIGHT, padx=20)

        body = theme.frame(self.root)
        body.pack(fill=tk.BOTH, expand=True, padx=16, pady=16)

        left = theme.frame(body, width=240)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 12))
        left.pack_propagate(False)
        theme.label(left, 'ROOMS', size=10, weight='bold',
                    color=theme.MUTED).pack(anchor='w', pady=(0, 8))
        self.rooms_frame = theme.frame(left)
        self.rooms_frame.pack(fill=tk.BOTH, expand=True)
        theme.button(left, 'Shutdown Server', self.server.shutdown,
                     danger=True, width=22, pady=8).pack(fill=tk.X, pady=(12, 0))

        right = theme.frame(body)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        details = theme.card(right, padx=16, pady=12)
        details.pack(fill=tk.X)
        theme.label(details, 'ROOM DETAILS', size=10, weight='bold',
                    color=theme.MUTED).pack(anchor='w', pady=(0, 10))

        host_row = theme.frame(details)
        host_row.pack(fill=tk.X, pady=2)
        theme.label(host_row, 'Host:', color=theme.MUTED,
                    width=18).pack(side=tk.LEFT)
        self.host_value = theme.label(host_row, '—')
        self.host_value.pack(side=tk.LEFT)

        sharing_row = theme.frame(details)
        sharing_row.pack(fill=tk.X, pady=2)
        theme.label(sharing_row, 'Sharing screen:', color=theme.MUTED,
                    width=18).pack(side=tk.LEFT)
        self.sharing_value = theme.label(sharing_row, '—')
        self.sharing_value.pack(side=tk.LEFT)

        control_row = theme.frame(details)
        control_row.pack(fill=tk.X, pady=2)
        theme.label(control_row, 'Remote control:', color=theme.MUTED,
                    width=18).pack(side=tk.LEFT)
        self.control_value = theme.label(control_row, '—')
        self.control_value.pack(side=tk.LEFT)

        theme.label(details, 'CLIENTS', size=10, weight='bold',
                    color=theme.MUTED).pack(anchor='w', pady=(12, 4))
        self.clients_frame = theme.frame(details)
        self.clients_frame.pack(fill=tk.X)

        log_card = theme.card(right, padx=12, pady=10)
        log_card.pack(fill=tk.BOTH, expand=True, pady=(12, 0))
        theme.label(log_card, 'DATA FLOW', size=10, weight='bold',
                    color=theme.MUTED).pack(anchor='w', pady=(0, 8))
        log_frame = theme.frame(log_card)
        log_frame.pack(fill=tk.BOTH, expand=True)
        self.log_text = theme.text(log_frame, state='disabled')
        scrollbar = tk.Scrollbar(log_frame, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    def run(self):
        self.root.protocol('WM_DELETE_WINDOW', self.server.shutdown)
        self.root.mainloop()

    def poll(self):
        if not self.server.running.is_set():
            self.root.destroy()
            return
        self.sync_room_buttons()
        self.sync_details()
        self.drain_log()
        self.root.after(100, self.poll)

    def select_room(self, room_code):
        self.selected_room = room_code
        self.clients_signature = None
        self.sync_room_buttons()
        self.sync_details()

    def sync_room_buttons(self):
        room_codes = self.server.room_codes()
        if tuple(room_codes) != tuple(self.room_buttons):
            for button in self.room_buttons.values():
                button.destroy()
            self.room_buttons.clear()
            for room_code in room_codes:
                button = theme.button(
                    self.rooms_frame, f'Room {room_code}',
                    lambda code=room_code: self.select_room(code),
                    width=22, pady=6)
                button.pack(fill=tk.X, pady=4)
                self.room_buttons[room_code] = button

        if self.selected_room not in room_codes:
            self.selected_room = room_codes[0] if room_codes else None
            self.clients_signature = None

        for room_code, button in self.room_buttons.items():
            selected = room_code == self.selected_room
            button.configure(bg=theme.ACCENT if selected else theme.SURFACE_ALT,
                             activebackground=(theme.ACCENT_HOVER if selected
                                               else theme.SURFACE_HOVER))

    def sync_details(self):
        if self.selected_room is None:
            self.host_value.configure(text='—')
            self.sharing_value.configure(text='—')
            self.control_value.configure(text='—')
            for child in self.clients_frame.winfo_children():
                child.destroy()
            self.clients_signature = None
            return

        details = self.server.room_details(self.selected_room)
        host = details['host']
        self.host_value.configure(text=host['ip'] if host else '—')
        self.sharing_value.configure(
            text='ON' if host and host['sharing_screen'] else 'OFF',
            fg=theme.ACCENT if host and host['sharing_screen'] else theme.MUTED)
        self.control_value.configure(
            text='ON' if host and host['allow_remote_control'] else 'OFF',
            fg=(theme.ACCENT if host and host['allow_remote_control']
                else theme.MUTED))

        if details['clients'] == self.clients_signature:
            return
        self.clients_signature = details['clients']
        for child in self.clients_frame.winfo_children():
            child.destroy()
        for ip, role in self.clients_signature:
            theme.label(self.clients_frame, f'{role}: {ip}',
                        color=theme.ACCENT if role == 'host' else theme.TEXT).pack(
                            anchor='w', pady=2)

    def drain_log(self):
        while True:
            try:
                message = self.server.log_queue.get_nowait()
            except Empty:
                break
            self.log_text.configure(state='normal')
            self.log_text.insert(tk.END,
                                 f"[{time.strftime('%H:%M:%S')}] {message}\n")
            if int(self.log_text.index('end-1c').split('.')[0]) > 400:
                self.log_text.delete('1.0', '2.0')
            self.log_text.see(tk.END)
            self.log_text.configure(state='disabled')
