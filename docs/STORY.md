# The story behind High Native

*Written while the working name was Natural Language Programming. A programming language for the average Joe and the average Jane: easy to read, easy to start, and capable enough to build real things.*

**Idea started:** 29 April 2025  

---

## Where it started

On 29 April 2025 I forked [py-myopl-code](https://github.com/davidcallanan/py-myopl-code), David Callanan's code for his "Make your own programming language in Python" tutorial series. I had the idea of making my own language and wanted to learn how one is built first. That fork was my first real step towards this project.

The idea has changed as I've gained experience. This document describes where it stands now.

## Why I'm building this

Coding seems to be dying, and actually learning and understanding code is becoming a dying art. People prompt, and models write the code for them.

The problem is that they don't truly understand that code. It can be sloppy, and a lot of people look down on AI-generated code, apps and tools. A common view is that AI is killing real coding and filling the world with slop because nobody understands what they are shipping.

But look at what people are already doing: they write their ideas in natural, everyday words and get back code that runs. I want a bridge between how people speak and how software is written.

## The problem, in a scenario

Someone with an idea asks a model to build it. The model writes it in C#, Flutter or another language. The person has no idea what is going on inside, so when something is wrong all they can say, again and again, is:

> "Make it better." "Make it faster." "Make it prettier."

Now imagine the model writes it in a language that person can read. They still hand the whole project to the model if they want to, but they can go back, open the code, understand roughly what it does, inspect it, and ask for specific changes with far more information.

## Who it is for

The average person, including people who technically can't do anything in coding or programming. I want to give them a tool with power comparable to a cheap, small AI model: those models can make decent websites and apps that at least boot up, even if they are unoptimised or a bit sloppy.

Even someone who never becomes able to write code should be able to build things easily with it, or at the very least understand it enough that their software is less sloppy than it would have been, with or without generative AI.

## What the language should be

### Close to how we speak, but disciplined

This is not plain English. It should still look like well-structured code, with parentheses, angle brackets and semicolons, while reading as close to natural speech as possible. Disciplined, not loosey-goosey.

Instead of thinking in terms of functions, bodies and classes, you should be able to create things by describing what they do.

### Understandable without training

Someone with no training should understand at least 60% of a program. Reading it should not take a degree or six months of videos, and neither should learning it.

### Like Python, but far easier to get into

It should give the same feeling Python gives its users, of being approachable, while being much easier to start with than standard Python and as versatile as possible.

### Run it immediately

In my Flutter work, testing a change can mean running a build and waiting for it to compile. Here I want the Python approach: write a complete function and test it straight away, even when the rest of the project is unfinished.

### Fast

I still want speed in the range of C, C# or assembly.

## An illustration

None of this works yet, and the syntax is **not decided**. It only shows the direction:

```
define order_total using (price, quantity) {
    answer: price * quantity;
}

for_each order in list<order> unpaid_orders {
    if (order is overdue) {
        send_reminder(to: order.customer);
    }
}
```

## The goal

The ultimate goal is two things:

1. **The language.** This comes first.
2. **The Semantic Development Environment (SDE).** An IDE where software can be explored as connected nodes, from a whole application down to the code, with two-way sync between the nodes and the code. It is the secondary project and is on hold.


## Where it is going

| Stage | What happens |
| --- | --- |
| Start (done) | Began studying how a language is built (April 2025) |
| Define (done) | Decide what a beginner builds first and the core rules |
| Design (done) | Write sample programs and test them on non-programmers |
| Prototype (done) | Run those samples |
| Grow (now) | Friendly errors, a standard library, websites and apps |
| Speed | Make it fast without losing instant testing |
| SDE | Build the IDE on top of a usable language |

No dates are promised for future stages.

## Hard parts I know about

- AI models won't know a new language, so it needs a short specification, plenty of examples and clear errors that a model can use.
- Ease, versatility and very high speed pull against each other. Matching C or assembly is far harder than approaching C#.
- Websites and apps depend on libraries and platform tools.

## More

- [Rulebook](RULEBOOK.md): the rules of the language
- [Learn High Native](LEARN.md)
