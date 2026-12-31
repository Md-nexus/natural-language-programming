"""Desktop windows, drawing and simple games, on Python's own tkinter."""

from . import runtime as rt

_window = None      # (tkinter, root, canvas, panel)
_problem = []


def _open():
    if _window is None:
        raise rt.Failure("Open a window first with window_open.")
    return _window


def _run(action, *values):
    """Runs one of your actions. A problem closes the window and is then reported as usual."""
    try:
        rt.call(action, "does", *values)
    except BaseException as error:
        _problem.append(error)
        window_close()


def window_open(title, width=400, height=300):
    global _window
    if rt.screen is not None:
        raise rt.Failure("A website can't open a desktop window.")
    if _window is not None:
        raise rt.Failure("A window is already open.")
    try:
        import tkinter
        root = tkinter.Tk()
    except ImportError:
        raise rt.Failure("Windows need tkinter. On Ubuntu, run: sudo apt install python3-tk") from None
    except Exception:
        raise rt.Failure("I couldn't open a window. There may be no screen here.") from None
    root.title(rt.words(title))
    root.protocol("WM_DELETE_WINDOW", window_close)    # the close button
    try:
        width, height = rt._whole(width, "A width"), rt._whole(height, "A height")
    except rt.Failure:
        root.destroy()
        raise
    canvas = tkinter.Canvas(root, width=width, height=height, background="white", highlightthickness=0)
    canvas.pack()
    panel = tkinter.Frame(root)
    panel.pack(fill="x")
    _window = tkinter, root, canvas, panel


def window_label(text):
    tkinter, _, _, panel = _open()
    label = tkinter.Label(panel, text=rt.words(text))
    label.pack()
    return label


def window_button(label, does):
    tkinter, _, _, panel = _open()
    button = tkinter.Button(panel, text=rt.words(label), command=lambda: _run(does))
    button.pack()
    return button


def window_box(label):
    tkinter, _, _, panel = _open()
    tkinter.Label(panel, text=rt.words(label)).pack()
    box = tkinter.Entry(panel)
    box.pack()
    return box


def window_value(box):
    tkinter = _open()[0]
    if not isinstance(box, tkinter.Entry):
        raise rt.Failure("window_value needs a box made by window_box.")
    return box.get()


def window_set(part, text):
    tkinter = _open()[0]
    if isinstance(part, tkinter.Entry):
        part.delete(0, "end")
        part.insert(0, rt.words(text))
    elif isinstance(part, (tkinter.Label, tkinter.Button)):
        part.config(text=rt.words(text))
    else:
        raise rt.Failure("window_set needs a label, button or box from this window.")


def _numbers(*values):
    for value in values:
        if not rt._number(value):
            raise rt.Failure(f"A place or size in a window needs a number, not {rt.words(value)}.")


def _draw(make, *places, **options):
    try:
        make(*places, **options)
    except Exception:
        raise rt.Failure("I couldn't draw that. Check the numbers and the colour.") from None


def window_circle(x, y, radius, colour="black"):
    _numbers(x, y, radius)
    _draw(_open()[2].create_oval, x - radius, y - radius, x + radius, y + radius, fill=colour, outline=colour)


def window_rectangle(x, y, width, height, colour="black"):
    _numbers(x, y, width, height)
    _draw(_open()[2].create_rectangle, x, y, x + width, y + height, fill=colour, outline=colour)


def window_line(x, y, to_x, to_y, colour="black"):
    _numbers(x, y, to_x, to_y)
    _draw(_open()[2].create_line, x, y, to_x, to_y, fill=colour)


def window_text(text, x, y, colour="black"):
    _numbers(x, y)
    _draw(_open()[2].create_text, x, y, text=rt.words(text), fill=colour)


def window_clear():
    _open()[2].delete("all")


def window_on_key(does):
    _open()[1].bind("<KeyPress>", lambda event: _run(does, event.keysym))


def window_on_click(does):
    _open()[2].bind("<Button-1>", lambda event: _run(does, event.x, event.y))


def window_every(seconds, does):
    root = _open()[1]
    if isinstance(seconds, rt.Duration):    # window_every(2 seconds, ...)
        size = {"second": 1, "minute": 60, "hour": 3600}.get(seconds.unit.rstrip("s"))
        seconds = seconds.amount * size if size else seconds
    if not rt._number(seconds) or seconds <= 0:
        raise rt.Failure("window_every needs a number of seconds above zero.")
    wait = max(int(seconds * 1000), 10)

    def again():
        _run(does)
        if _window is not None:
            root.after(wait, again)

    root.after(wait, again)


def window_close():
    global _window
    if _window is not None:
        root, _window = _window[1], None
        root.destroy()


def window_show():
    """Keeps the window open until it is closed."""
    _open()[1].mainloop()
    window_close()
    if _problem:
        raise _problem.pop()
