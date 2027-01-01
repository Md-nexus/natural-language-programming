/* Colours, shapes and word finishing. The words come from highnative/helper.py. */
(function (root) {
  const escape = (s) => s.replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
  const blank = (s) => s.replace(/"""[\s\S]*?(?:"""|$)|"(?:\\.|[^"\\\n])*"?|\/\/[^\n]*/g, (m) => m.replace(/[^\n]/g, " "));

  function colour(code, words) {
    const all = new RegExp(words.colours.map(([, p]) => "(" + p + ")").join("|"), "g");
    let out = "", done = 0;
    for (const found of code.matchAll(all)) {
      let kind = words.colours[found.slice(1).findIndex((g) => g !== undefined)][0];
      if (kind === "word") kind = words.keywords.includes(found[0]) ? "keyword" : found[0] in words.actions ? "action" : "";
      out += escape(code.slice(done, found.index));
      out += kind ? `<span class="hn-${kind}">${escape(found[0])}</span>` : escape(found[0]);
      done = found.index + found[0].length;
    }
    return out + escape(code.slice(done)) + "\n";
  }

  /* The item of the closest for_each around this place, if any. */
  function loopItem(before) {
    const open = [], code = blank(before);
    for (let i = 0; i < code.length; i++) {
      if (code[i] === "{") open.push(/\bfor_each\s+([^\W\d]\w*)\s+in\b[^{};]*$/.exec(code.slice(0, i))?.[1]);
      if (code[i] === "}") open.pop();
    }
    return open.filter(Boolean).pop();
  }

  /* What to put in place of the word just typed. key is "Tab", " " or "(". Null leaves the typing alone. */
  function expand(text, at, key, words) {
    const before = text.slice(0, at);
    const word = /[A-Za-z_]\w*$/.exec(before)?.[0];
    if (!word || /^\w/.test(text.slice(at))) return null;
    const lead = before.slice(0, -word.length), code = blank(before);
    if (!code.endsWith(word)) return null;                       // inside text or a comment
    const line = lead.slice(lead.lastIndexOf("\n") + 1);
    const starts = /(^|[{};])\s*$/.test(blank(line));
    let shape = null;
    if (Object.hasOwn(words.shapes, word) && starts) shape = words.shapes[word];
    else if (Object.hasOwn(words.actions, word) && key !== " ") {
      const item = word === "show" && starts && loopItem(lead);
      shape = item ? words.numbered.replace(/ITEM/g, item) : words.actions[word] + (starts ? ";" : "");
    }
    if (shape === null) return null;
    const indent = /^[ \t]*/.exec(line)[0];
    shape = shape.replace(/\n/g, "\n" + indent);
    const cursor = shape.indexOf("|");
    return { from: at - word.length, to: at, insert: shape.replace("|", ""), cursor: at - word.length + cursor };
  }

  /* Words that could finish the one being typed: names in the program first. */
  function finish(text, at, words) {
    const start = /[A-Za-z_]\w*$/.exec(text.slice(0, at))?.[0];
    if (!start) return { start: "", found: [] };
    const own = [...blank(text).matchAll(/\b(?:set|keep|define|thing|for_each|page|section)\s+(?:outside\s+)?([A-Za-z_]\w*)/g)].map((m) => m[1]);
    const all = [...new Set([...own, ...words.keywords, ...Object.keys(words.actions)])];
    return { start, found: all.filter((w) => w.startsWith(start) && w !== start) };
  }

  const VALUES = ["yes", "no", "nothing", "not", "today", "tomorrow", "yesterday", "now"];
  const BETWEEN = ["and", "or", "is", "is_not", "is_more_than", "is_less_than", "is_at_least", "is_at_most", "contains", "in", "times", "was"];
  const NEW_NAME = /\b(set|keep|keep_for_visitor|define|thing|for_each|page|section|style|movement)\s+(outside\s+)?$/;

  /* The blocks still open at the end of this code: what opened each, and where. */
  function blocks(code) {
    const open = [];
    for (let i = 0, last = 0; i < code.length; i++) {
      if (code[i] === "{") open.push({ at: i, head: code.slice(last, i).trim() });
      if (code[i] === "}") open.pop();
      if ("{};".includes(code[i])) last = i + 1;
    }
    return open;
  }

  /* The names the program has made that can be used here, nearest first. */
  function names(text, at) {
    const code = blank(text), found = new Map(), open = blocks(code.slice(0, at)).map((b) => b.at);
    const inside = (from) => { const brace = code.indexOf("{", from); return brace < 0 || open.includes(brace); };
    const add = (name, kind, detail, where) => {
      if (where <= at && where + name.length >= at) return;       // the one being typed
      const before = where < at;
      const near = before ? at - where : code.length + where;
      if (!found.has(name) || near < found.get(name).near) found.set(name, { name, kind, detail, near });
    };
    for (const m of code.matchAll(/\b(set|keep|keep_for_visitor|define|thing|for_each|page|section)\s+(?:outside\s+)?([A-Za-z_]\w*)/g)) {
      const [all, how, name] = m, where = m.index + all.length - name.length;
      if (/^(set|keep)/.test(how) && where < at && /^\w+\s*=[^;{}\n]*$/.test(code.slice(where, at))) continue;
      if (how === "for_each") { if (inside(where)) add(name, "variable", "item of this loop", where); }
      else add(name, how === "define" ? "action" : "variable",
        how === "define" ? "your action" : how === "set" || how.startsWith("keep") ? "your variable" : "your " + how, where);
    }
    for (const m of code.matchAll(/\busing\s*\(([^)]*)\)/g))
      if (inside(m.index))
        for (const p of m[1].matchAll(/(?:^|,)\s*([A-Za-z_]\w*)/g)) add(p[1], "variable", "input", m.index + m[0].indexOf(p[1]));
    return [...found.values()].sort((a, b) => a.near - b.near);
  }

  /* The action whose "(" is still open just before here. */
  function call(code) {
    let depth = 0;
    for (let i = code.length - 1; i >= 0 && !";{}".includes(code[i]); i--) {
      if (code[i] === ")") depth++;
      if (code[i] === "(") {
        if (depth) depth--;
        else return /([A-Za-z_]\w*)\s*$/.exec(code.slice(0, i))?.[1] ?? null;
      }
    }
    return null;
  }

  /* Starting letters first, then shortened words, as "asn" for ask_number: a skip may only land after "_". */
  function rank(list, typed) {
    const low = typed.toLowerCase();
    const score = ({ label }) => {
      const name = label.toLowerCase();
      if (name.startsWith(low)) return 0;
      if (low.length < 2 || name[0] !== low[0]) return null;
      let last = 0;
      for (const c of low.slice(1)) {
        if (name[last + 1] === c) { last++; continue; }
        const part = name.indexOf("_" + c, last + 1);
        if (part < 0) return null;
        last = part + 1;
      }
      return 1;
    };
    return list.map((item) => [score(item), item]).filter(([s]) => s !== null).sort((a, b) => a[0] - b[0]).map(([, item]) => item);
  }

  /* Everything that could be written here. asked is true for Ctrl+Space, or just after a "(". */
  function complete(text, at, words, asked) {
    const word = /[A-Za-z_]\w*$/.exec(text.slice(0, at))?.[0] ?? "";
    if ((!word && !asked) || /^\w/.test(text.slice(at))) return null;
    const lead = text.slice(0, at - word.length);
    if (/[\w.]$/.test(lead)) return null;                               // a number or a field
    let code = blank(lead), inText = false;
    if (!blank(text.slice(0, at)).endsWith(word) || (!word && /"[^"\n]*$/.test(lead) && !code.endsWith(lead.slice(-1)))) {
      if (!/"[^"\n]*\{[^{}"\n]*$/.test(lead)) return null;             // plain text or a comment
      inText = true;
    }
    if (NEW_NAME.test(code)) return null;                               // a new name is the writer's own
    const line = text.slice(at).split("\n")[0];
    const starts = !inText && /(^|[{};])\s*$/.test(code.slice(code.lastIndexOf("\n") + 1));
    const own = names(text, at);
    const plain = (label, kind, detail = kind) => ({ label, kind, detail, insert: label, cursor: label.length });
    const signature = (name) => name + "(" + (words.inputs[name] || []).join(", ") + ")";
    const shape = (name, from, kind, detail) => {
      const typed = lead + name, made = /^\s*$/.test(line) || /^[;)\]}\s]*$/.test(line) ? expand(typed, typed.length, "Tab", words) : null;
      if (!made) return plain(name, kind, detail);
      let insert = made.insert, cursor = made.cursor - made.from;
      if (line.startsWith("(")) return plain(name, kind, detail);
      if (insert.endsWith(";") && /^\s*;/.test(line)) insert = insert.slice(0, -1);
      return { label: from, kind, detail, insert, cursor: Math.min(cursor, insert.length) };
    };
    const mine = own.map((n) => n.kind === "action"
      ? { ...plain(n.name, "action", n.detail), insert: n.name + "()", cursor: n.name.length + 1 }
      : plain(n.name, "variable", n.detail));
    const keyword = (k) => plain(k, "keyword");
    const action = (name) => shape(name, name, "action", signature(name));

    const open = blocks(code);
    let list;
    if (!inText && open.some((b) => /^(style|movement)\b/.test(b.head))) {
      if (/:[^;{}]*$/.test(code)) return null;
      list = words.styles.map((s) => ({ ...plain(s, "setting"), insert: s + ": ", cursor: s.length + 2 }));
    } else if (inText) {
      list = mine.filter((m) => m.kind === "variable");
    } else if (starts) {
      list = [...mine, ...Object.keys(words.shapes).map((n) => shape(n, n, "shape", "keyword")),
        ...Object.keys(words.actions).map(action)];
    } else if (/([=(,\[+\-*\/<>:]|\b(and|or|not|in|is|is_not|is_more_than|is_less_than|is_at_least|is_at_most|contains|from|to|was|repeat)\b)\s*$/.test(code)) {
      const inside = /[(,]\s*$/.test(code) && call(code);
      const named = inside && /,\s*$/.test(code) ? (words.inputs[inside] || []).slice(1)
        .map((n) => ({ ...plain(n, "input", "input of " + inside), insert: n + ": ", cursor: n.length + 2 })) : [];
      list = [...mine, ...named,
        ...Object.keys(words.actions).filter((n) => !words.silent.includes(n)).map(action), ...VALUES.map(keyword)];
    } else {
      list = BETWEEN.map(keyword);                                      // after a value
    }
    const seen = new Set();
    const items = rank(list, word).filter((i) => !seen.has(i.label) && seen.add(i.label));
    return items.length ? { from: at - word.length, word, items } : null;
  }

  /* Grey text: how the chosen item would finish the line. Null where it would not fit. */
  function preview(text, at, made, item) {
    const line = text.slice(at).split("\n")[0];
    if (!/^[\s)\]};,]*$/.test(line) || !item.insert.startsWith(made.word) || item.insert === made.word) return null;
    if (line.trim() && item.insert.includes("\n")) return null;
    return { at, rest: item.insert.slice(made.word.length) };
  }

  function suggest(text, at, words) {
    const made = complete(text, at, words);
    if (!made || !preview(text, at, made, made.items[0])) return null;
    const item = made.items[0];
    return { at, from: made.from, insert: item.insert, cursor: made.from + item.cursor, rest: item.insert.slice(made.word.length) };
  }

  /* A condition that mixes "and" with "or": both readings, for the writer to pick. */
  function groups(text, at) {
    const code = blank(text);
    for (const found of code.matchAll(/\b(?:if|or_if|while)\s*\(/g)) {
      const from = found.index + found[0].length;
      const parts = [], joins = [];
      let depth = 0, last = from, to = from;
      for (; to < code.length; to++) {
        if ("([{".includes(code[to])) depth++;
        else if (")]}".includes(code[to])) { if (!depth) break; depth--; }
        else if (!depth) {
          const join = /^(and|or)\b/.exec(code.slice(to));
          if (join && !/\w/.test(code[to - 1])) {
            parts.push(text.slice(last, to).trim());
            joins.push(join[1]);
            last = to + join[1].length;
            to = last - 1;
          }
        }
      }
      if (at < from || at > to + 1 || code[to] !== ")") continue;
      parts.push(text.slice(last, to).trim());
      if (!joins.includes("and") || !joins.includes("or") || !parts.every(Boolean)) continue;
      const choices = ["and", "or"].map((tight) => {
        const runs = [[parts[0]]], between = [];
        joins.forEach((join, i) => {
          if (join === tight) runs[runs.length - 1].push(parts[i + 1]);
          else { between.push(join); runs.push([parts[i + 1]]); }
        });
        const written = (run) => run.length > 1 ? "(" + run.join(` ${tight} `) + ")" : run[0];
        const said = (run) => run.length === 1 ? run[0] : tight === "and" ? run.join(" and ") + " together" : "either " + run.join(" or ");
        const join = (say) => runs.slice(1).reduce((all, run, i) => `${all}${say === said ? "," : ""} ${between[i]} ${say(run)}`, say(runs[0]));
        return { insert: join(written), says: join(said) };
      });
      return { from, to, choices };
    }
    return null;
  }

  /* Puts all of it on a textarea that lies over a <pre>. hint shows the choices. */
  function attach(box, paint, hint, words) {
    const menu = document.createElement("div");
    menu.className = "hn-menu";
    menu.setAttribute("role", "listbox");
    menu.style.cssText = "position:absolute;z-index:5;display:none;max-height:13.5em;overflow:auto;min-width:16em;max-width:90%;" +
      "background:Canvas;color:CanvasText;border:1px solid GrayText;border-radius:6px;box-shadow:0 6px 20px #0004;font:13px/1.5 ui-monospace,monospace";
    box.parentNode.append(menu);
    let open = null, chosen = 0;                                 // what complete() found, and the marked row

    const show = () => {                                         // the program, grey text and the list
      paint.innerHTML = colour(box.value, words);
      paint.scrollTop = box.scrollTop; paint.scrollLeft = box.scrollLeft;
      menu.style.display = "none";
      if (!open) return;
      const walk = document.createTreeWalker(paint, NodeFilter.SHOW_TEXT);
      let left = open.at, node = walk.nextNode();
      while (left > node.length) { left -= node.length; node = walk.nextNode(); }
      const grey = document.createElement("span");
      grey.className = "hn-ghost";
      grey.style.cssText = "color: inherit; opacity: .45";
      const ghost = preview(box.value, open.at, open, open.items[chosen]);
      // Lines added in the middle of a program would move what is under the pointer, so keep to one.
      if (ghost) grey.textContent = box.value.slice(open.at).trim() ? ghost.rest.replace(/\n\s*/g, " ") : ghost.rest;
      node.parentNode.insertBefore(grey, node.splitText(left));

      menu.replaceChildren(...open.items.slice(0, 50).map((item, i) => {
        const row = document.createElement("div"), name = document.createElement("span"), detail = document.createElement("span");
        row.setAttribute("role", "option");
        row.setAttribute("aria-selected", i === chosen);
        row.style.cssText = "display:flex;justify-content:space-between;gap:2em;padding:0 8px;cursor:pointer;white-space:nowrap" +
          (i === chosen ? ";background:Highlight;color:HighlightText" : "");
        name.textContent = item.label;
        detail.textContent = item.detail;
        detail.style.cssText = "opacity:.65;overflow:hidden;text-overflow:ellipsis";
        row.append(name, detail);
        row.onmousedown = (event) => { event.preventDefault(); chosen = i; accept(); };
        return row;
      }));
      menu.style.display = "block";
      const here = grey.getBoundingClientRect(), frame = box.parentNode.getBoundingClientRect();
      const line = parseFloat(getComputedStyle(box).lineHeight) || 21;
      const top = (here.height ? here.top : here.bottom) - frame.top;
      const below = top + line;
      menu.style.top = (below + menu.offsetHeight > box.parentNode.clientHeight && top > menu.offsetHeight ? top - menu.offsetHeight : below) + "px";
      menu.style.left = Math.max(0, Math.min(here.left - frame.left, box.parentNode.clientWidth - menu.offsetWidth)) + "px";
      menu.children[chosen].scrollIntoView({ block: "nearest" });
    };
    const draw = () => { open = null; show(); };
    const offer = (asked) => {
      const at = box.selectionStart;
      const made = at === box.selectionEnd ? complete(box.value, at, words, asked) : null;
      open = made && { ...made, at };
      chosen = 0;
      show();
    };
    const put = (from, to, insert) => {                          // execCommand keeps Ctrl+Z working
      box.setSelectionRange(from, to);
      if (!document.execCommand("insertText", false, insert)) box.setRangeText(insert, from, to, "end");
      draw();
    };
    let opened = -1, stepped = -1;                               // just after a shape's own "(" or "="
    const place = (cursor) => {                                  // put the caret, and offer inputs after a "("
      box.setSelectionRange(cursor, cursor);
      opened = box.value[cursor - 1] === "(" ? cursor : -1;
      if (box.value[cursor - 1] === "(") offer(true); else draw();
    };
    function accept() {
      const item = open.items[chosen], { from, at } = open;
      put(from, at, item.insert);
      place(from + item.cursor);
    }
    const gap = () => {                                          // just after a "=" or "," of the program
      const before = box.value.slice(0, box.selectionStart).trimEnd();
      return /[=,]$/.test(before) && blank(box.value).slice(0, before.length).endsWith(before.slice(-1));
    };
    const remind = () => {                                       // what the action around the caret takes
      const name = call(blank(box.value.slice(0, box.selectionStart)));
      if (name && words.inputs[name]) hint.textContent = name + "(" + words.inputs[name].join(", ") + ")";
    };

    box.addEventListener("input", (event) => {
      hint.textContent = "";
      const typed = event.inputType === "insertText" && event.data?.length === 1;
      if (typed && /[\w({]/.test(event.data)) offer(/[({]/.test(event.data));
      else if (event.inputType === "deleteContentBackward" && open) offer(false);
      else if (typed && event.data === " " && gap()) offer(true);
      else draw();
      remind();
      const mixed = groups(box.value, box.selectionStart);
      if (!mixed) return;
      hint.textContent = '"and" is mixed with "or". Which do you mean? ';
      for (const choice of mixed.choices) {
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = choice.says;
        button.title = "Writes " + choice.insert;
        button.onclick = () => { box.focus(); put(mixed.from, mixed.to, choice.insert); };
        hint.append(button, " ");
      }
    });
    document.addEventListener("selectionchange", () => {         // the caret moved away
      if (open && (box.selectionStart !== open.at || box.selectionEnd !== open.at)) draw();
    });
    box.addEventListener("blur", draw);
    box.addEventListener("scroll", show);
    box.addEventListener("keydown", (event) => {
      if (event.isComposing) return;
      if (event.ctrlKey && event.code === "Space") { event.preventDefault(); offer(true); return; }
      if (event.ctrlKey || event.metaKey || event.altKey || box.selectionStart !== box.selectionEnd) return;
      const at = box.selectionStart, text = box.value, key = event.key;
      if (key === "Tab" && event.shiftKey) return;               // leaves the box, for keyboard users
      if (open && open.at === at) {
        const count = Math.min(open.items.length, 50);
        if (key === "ArrowDown" || key === "ArrowUp") {
          event.preventDefault();
          chosen = (chosen + (key === "ArrowDown" ? 1 : count - 1)) % count;
          show();
          return;
        }
        if (key === "Escape") { event.preventDefault(); draw(); return; }
        const item = open.items[chosen];
        const finished = item.insert === open.word;              // already written: Enter starts a new line
        if (key === "Tab" || (key === "Enter" && open.word !== "" && !finished)) { event.preventDefault(); accept(); return; }
      }
      if (key === " " && at === stepped) { event.preventDefault(); stepped = -1; offer(true); return; }   // already there
      const named = (key === "Tab" || key === "=") && /(^|[{};\n])\s*(?:set|keep|keep_for_visitor)\s+[A-Za-z_]\w* *$/.test(blank(text).slice(0, at))
        && /^ *= *(?=;)/.exec(text.slice(at));
      if (named) {                                               // Tab or "=" goes on from the name to its value
        event.preventDefault();
        const value = at + named[0].length;
        box.setSelectionRange(value, value);
        stepped = key === "=" ? value : -1;
        offer(true);
        return;
      }
      if (key === " " && /^ =/.test(text.slice(at)) && /(^|[{};\n])\s*(?:set|keep|keep_for_visitor)\s+[A-Za-z_]\w*$/.test(blank(text).slice(0, at))) {
        event.preventDefault(); draw(); box.setSelectionRange(at + 1, at + 1); return;             // that space is there
      }
      if (key === "(" && at === opened) { event.preventDefault(); opened = -1; return; }   // typed out of habit
      if (key === ")" && text[at] === ")") {                     // step over a ")" that is already there
        const line = blank(text).split("\n")[text.slice(0, at).split("\n").length - 1];
        if (line.split("(").length <= line.split(")").length) { event.preventDefault(); draw(); box.setSelectionRange(at + 1, at + 1); return; }
      }
      if (key === "Tab" || key === " " || key === "(") {
        const made = expand(text, at, key, words);
        if (made) {
          event.preventDefault();
          put(made.from, made.to, made.insert);
          place(made.cursor);
          return;
        }
      }
      if (key === "Tab") {
        event.preventDefault();
        const { start, found } = finish(text, at, words);
        if (found.length === 1) put(at, at, found[0].slice(start.length));
        else put(at, at, "    ");
      }
      if (key === "Enter") {
        const line = text.slice(text.lastIndexOf("\n", at - 1) + 1, at);
        const indent = /^[ \t]*/.exec(line)[0];
        const deeper = line.trimEnd().endsWith("{") ? "    " : "";
        event.preventDefault();
        put(at, at, "\n" + indent + deeper);
      }
    });
    draw();
    return draw;
  }

  const made = { colour, expand, finish, complete, suggest, groups, attach };
  if (typeof module !== "undefined") module.exports = made;
  else root.HN = made;
})(this);
