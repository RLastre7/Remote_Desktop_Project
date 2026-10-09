import tkinter as tk
import queue
import input

class InputHandler:
    def __init__(self,root):
        self.root: tk.TK = root
        self.root.bind("<Button-1>", self.on_click)
        self.root.bind("<Key>", self.on_key)
        self.event_queue:queue.Queue[input.Input] = queue.Queue()
        self.print_queue()

    def on_click(self,event) -> None:
        click = input.Input(input.InputType.click,(event.x,event.y))
        self.event_queue.put(click)

    def on_key(self,event) -> None:
        key = input.Input(input.InputType.key_press,event.keysym)
        self.event_queue.put((key))

    def print_queue(self):
        if not self.event_queue.empty():
            print(self.event_queue.get().to_json())
        self.root.after(100,self.print_queue)


if __name__ == '__main__':
    input_handler = InputHandler


