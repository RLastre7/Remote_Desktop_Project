import tkinter as tk
import queue
import user_interface.input as input

class InputHandler:
    def __init__(self, root, widget=None, send=None):
        self.root: tk.TK = root
        self.widget = widget if widget is not None else root
        self.widget.bind("<Button-1>", self.on_click)
        self.widget.bind("<MouseWheel>", self.on_scroll)
        self.widget.bind("<Button-4>", lambda event: self.on_scroll(event, 120))
        self.widget.bind("<Button-5>", lambda event: self.on_scroll(event, -120))
        self.root.bind("<Key>", self.on_key)
        self.event_queue: queue.Queue[input.Input] = queue.Queue()
        self.send = send
        self.dispatch_queue()

    def on_click(self, event) -> None:
        click = input.Input(input.InputType.click, (event.x, event.y))
        self.event_queue.put(click)

    def on_key(self, event) -> None:
        key = input.Input(input.InputType.key_press, event.keysym)
        self.event_queue.put(key)

    def on_scroll(self, event, delta=None) -> None:
        amount = delta if delta is not None else getattr(event, 'delta', 0)
        scroll = input.Input(input.InputType.scroll, amount)
        self.event_queue.put(scroll)

    def dispatch_queue(self):
        while not self.event_queue.empty():
            event = self.event_queue.get()
            if self.send is not None:
                self.send(event)
            else:
                print(event.to_json())
        self.root.after(50, self.dispatch_queue)
