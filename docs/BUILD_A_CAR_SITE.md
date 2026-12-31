# Build your own car website

The [Vanta site](../examples/car.hn) is one `.hn` file. You do not write HTML, CSS or JavaScript: High Native's own tools make the web page and draw the 3D shapes.

![The blueprint coming together as the page scrolls](images/vanta_scroll.gif)

Build a small one of your own in six steps. Each block is a whole program: save it as `mycar.hn`, run `./hn mycar.hn`, and keep it running. Saving the file updates the page.

## 1. A page

```hn
page home {
    heading("My car");
    show("Fast and friendly.");
}
```

## 2. A shape

`box_shape` takes where the box sits (x, y, z) and how big it is. `y` is up. `wheel_shape` takes a place, a radius and a width. Drag the picture to turn it.

```hn
define build_car {
    set car = [box_shape(0, y: 0, z: 0, width: 6, height: 1, depth: 3, colour: "crimson")];
    for_each x in [-2, 2] {
        for_each z in [-1.6, 1.6] {
            add(wheel_shape(x, y: -0.5, z: z, radius: 0.8, width: 0.4, spokes: 5), to: car);
        }
    }
    answer: car;
}

page home {
    heading("My car");
    show_3d(build_car(), description: "My car");
}
```

**Try it:** add a second, smaller box on top for the cabin.

## 3. A smooth body

`curve_shape` joins slices from back to front. Each slice is `[x, bottom, top, half_width]`.

```hn
define build_car {
    set body = [[-4, -0.4, 0.5, 1.2], [-2, -0.5, 1.0, 1.7], [1, -0.5, 0.8, 1.7], [4, -0.3, 0.2, 1.1]];
    set car = [curve_shape(body, colour: "royalblue", finish: "paint")];
    for_each x in [-2.4, 2.4] {
        for_each z in [-1.6, 1.6] {
            add(wheel_shape(x, y: -0.4, z: z, radius: 0.8, width: 0.5, spokes: 8), to: car);
        }
    }
    answer: car;
}

page home {
    heading("My car");
    show_3d(build_car(), description: "My car");
}
```

**Try it:** change one number in `body` at a time and watch what moves. The finishes are `paint`, `glass`, `matte` and `metal`.

## 4. A studio visitors can edit

`keep_for_visitor` remembers each visitor's choice. Inside a page or button, `set outside` changes it.

```hn
keep_for_visitor paint = "Red";
keep_for_visitor wing = yes;
set paints = {"Red": "#b0122a", "Blue": "#1c4fb8", "White": "#e9edf2"};

define build_car {
    set car = [box_shape(0, y: 0, z: 0, width: 6, height: 1, depth: 3, colour: paints[paint])];
    if (wing) { add(box_shape(-2.8, y: 1, z: 0, width: 0.6, height: 0.15, depth: 3, colour: "black"), to: car); }
    answer: car;
}

page home {
    heading("Studio");
    columns {
        show_3d(build_car(), description: "My car");
        card {
            set picked = colour_grid(paints, chosen: paint);
            if (not (picked is nothing)) { set outside paint = picked; }
            button("Wing on or off") { set outside wing = not wing; }
        }
    }
}
```

**Try it:** add `keep_for_visitor size = 1;` and buttons that change the wheel size.

## 5. More than one page

```hn
page home {
    top_menu { strong_text("MINE"); link("Home", to: home, icon: "home"); link("About", to: about); }
    heading("My car");
    link("Read about it", to: about, as_button: yes, icon: "arrow");
    footer { small_text("Made with High Native."); }
}

page about {
    top_menu { strong_text("MINE"); link("Home", to: home, icon: "home"); link("About", to: about); }
    heading("About");
    table({"Seats": "2", "Wheels": "4"});
}
```

On a phone, the menu's links fold behind a button.

## 6. The blueprint backdrop

```hn
define build_car {
    set car = [box_shape(0, y: 0, z: 0, width: 6, height: 1, depth: 3, colour: "white")];
    for_each x in [-2, 2] {
        for_each z in [-1.6, 1.6] { add(wheel_shape(x, y: -0.5, z: z, radius: 0.8, width: 0.4, spokes: 5), to: car); }
    }
    answer: car;
}

style page { background_colour: "#07090d"; colour: "#eef1f6"; }

page home {
    show_3d(build_car(), description: "My car coming together", look: "blueprint", behind_page: yes, on_scroll: yes);
    section start { heading("My car"); show("Scroll down."); }
    section body { subheading("The body"); show("One simple box."); }
    section wheels { subheading("The wheels"); show("Five spokes each."); }
}
```

## Where next

Read [car.hn](../examples/car.hn) from the top. It adds model pictures, three body shapes, a dealer finder and a sign-up box. A box that must be filled goes inside `form_area { }`, so it does not stop other buttons from working. [WEBSITES.md](WEBSITES.md) lists everything a page can do.

## Putting it online

The car site only remembers each visitor's own choices, so it can run on Vercel. `Dockerfile.vercel`
at the top of this project runs `examples/car.hn` with each visitor's values in a signed cookie.
In the Vercel project, set `HN_COOKIE_KEY` to a long random secret, and change
`HN_PUBLIC_ADDRESS` in that file to your own address.

For any other host, `python3 -m highnative --publish examples/car.hn` makes a server package, and
`PUBLISH.md` inside it lists the settings.
