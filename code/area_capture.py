import pyautogui
from tkinter import Toplevel, Canvas, BOTH


def capture_area(root):

    result = {"region": None}

    overlay = Toplevel(root)
    overlay.attributes("-fullscreen", True)
    overlay.attributes("-alpha", 0.3)
    overlay.configure(bg="black")
    overlay.attributes("-topmost", True)

    canvas = Canvas(overlay, cursor="cross", bg="black")
    canvas.pack(fill=BOTH, expand=True)

    start_x = start_y = rect = None

    def cancel(event=None):
        overlay.destroy()

    def on_mouse_down(event):
        nonlocal start_x, start_y, rect
        start_x = overlay.winfo_pointerx()
        start_y = overlay.winfo_pointery()
        rect = canvas.create_rectangle(start_x, start_y, start_x, start_y, outline="red", width=2)

    def on_mouse_drag(event):
        current_x = overlay.winfo_pointerx()
        current_y = overlay.winfo_pointery()
        canvas.coords(rect, start_x, start_y, current_x, current_y)

    def on_mouse_up(event):
        end_x = overlay.winfo_pointerx()
        end_y = overlay.winfo_pointery()

        left = min(start_x, end_x)
        top = min(start_y, end_y)
        width = abs(end_x - start_x)
        height = abs(end_y - start_y)

        if width > 10 and height > 10:
            result["region"] = (left, top, width, height)

        overlay.destroy()

    canvas.bind("<ButtonPress-1>", on_mouse_down)
    canvas.bind("<B1-Motion>", on_mouse_drag)
    canvas.bind("<ButtonRelease-1>", on_mouse_up)

    canvas.bind("<Button-3>", cancel)
    overlay.bind("<Escape>", cancel)

    root.wait_window(overlay)

    return result["region"]