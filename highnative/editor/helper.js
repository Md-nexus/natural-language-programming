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

  /* Grey text offered after the word being typed, or null. Tab takes it. */
  function suggest(text, at, words) {
    const word = /[A-Za-z_]\w*$/.exec(text.slice(0, at))?.[0];
    if (!word || !/^[ \t\r]*(\n|$)/.test(text.slice(at))) return null;   // only at the end of a line
    const lead = text.slice(0, at - word.length), code = blank(text.slice(0, at));
    if (!code.endsWith(word) || lead.endsWith(".")) return null;        // text, comment or a field
    if (/\b(set|keep|keep_for_visitor|define|thing|for_each|page|section|style|movement)\s+(outside\s+)?$/.test(lead)) return null;  // a new name
    const open = [];
    for (const found of blank(lead).matchAll(/[{}]/g)) {
      if (found[0] === "}") open.pop();
      else open.push(/(^|[{};\n])\s*(style|movement)\b[^{};\n]*$/.test(blank(lead).slice(0, found.index)));
    }
    if (open.includes(true)) return null;                               // style settings are not actions
    const starts = /(^|[{};])\s*$/.test(blank(lead.slice(lead.lastIndexOf("\n") + 1)));
    const rest = lead + text.slice(at);
    const own = [...blank(rest).matchAll(/\b(?:set|keep|define|thing|for_each|page|section)\s+(?:outside\s+)?([A-Za-z_]\w*)/g)].map((m) => m[1]);
    const shaped = starts ? Object.keys(words.shapes) : [];
    const known = [...own, ...shaped, ...words.keywords, ...Object.keys(words.actions)];
    const has = shaped.includes(word) || Object.hasOwn(words.actions, word);
    const name = has ? word : own.includes(word) || words.keywords.includes(word) ? null : known.find((w) => w.startsWith(word));
    if (!name) return null;
    const typed = lead + name;
    const made = !own.includes(name) && expand(typed, typed.length, "Tab", words);
    const insert = made ? made.insert : name;
    const cursor = made ? made.cursor - made.from : insert.length;
    if (!insert.startsWith(word) || insert === word) return null;
    return { at, from: at - word.length, insert, cursor: at - word.length + cursor, rest: insert.slice(word.length) };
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
    let ghost = null;
    const show = () => {                                         // the program, with any grey text in it
      paint.innerHTML = colour(box.value, words);
      if (ghost) {
        const walk = document.createTreeWalker(paint, NodeFilter.SHOW_TEXT);
        let left = ghost.at, node = walk.nextNode();
        while (left > node.length) { left -= node.length; node = walk.nextNode(); }
        const grey = document.createElement("span");
        grey.className = "hn-ghost";
        grey.style.cssText = "color: inherit; opacity: .45";
        // Lines added in the middle of a program would move what is under the pointer, so keep to one.
        grey.textContent = box.value.slice(ghost.at).trim() ? ghost.rest.replace(/\n\s*/g, " ") : ghost.rest;
        node.parentNode.insertBefore(grey, node.splitText(left));
      }
      paint.scrollTop = box.scrollTop; paint.scrollLeft = box.scrollLeft;
    };
    const draw = () => { ghost = null; show(); };
    const offer = () => { ghost = box.selectionStart === box.selectionEnd ? suggest(box.value, box.selectionStart, words) : null; show(); };
    document.addEventListener("selectionchange", () => {         // the caret moved away
      if (ghost && (box.selectionStart !== ghost.at || box.selectionEnd !== ghost.at)) draw();
    });
    box.addEventListener("blur", draw);
    const put = (from, to, insert) => {                          // execCommand keeps Ctrl+Z working
      box.setSelectionRange(from, to);
      if (!document.execCommand("insertText", false, insert)) box.setRangeText(insert, from, to, "end");
      draw();
    };
    box.addEventListener("input", () => {
      hint.textContent = "";
      offer();
      const mixed = groups(box.value, box.selectionStart);
      if (!mixed) return;
      hint.append('"and" is mixed with "or". Which do you mean? ');
      for (const choice of mixed.choices) {
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = choice.says;
        button.title = "Writes " + choice.insert;
        button.onclick = () => { box.focus(); put(mixed.from, mixed.to, choice.insert); };
        hint.append(button, " ");
      }
    });
    box.addEventListener("scroll", show);
    let opened = -1;                                             // just after a shape's own "("
    box.addEventListener("keydown", (event) => {
      if (event.isComposing || event.ctrlKey || event.metaKey || event.altKey || box.selectionStart !== box.selectionEnd) return;
      const at = box.selectionStart, text = box.value, key = event.key;
      if (key === "Tab" && event.shiftKey) return;               // leaves the box, for keyboard users
      if (key === "Escape" && ghost) { event.preventDefault(); draw(); return; }
      if (key === "Tab" && ghost && ghost.at === at) {
        event.preventDefault();
        const taken = ghost;
        put(taken.from, at, taken.insert);
        box.setSelectionRange(taken.cursor, taken.cursor);
        opened = box.value[taken.cursor - 1] === "(" ? taken.cursor : -1;
        draw();
        return;
      }
      if (key === "(" && at === opened) { event.preventDefault(); opened = -1; return; }   // typed out of habit
      if (key === ")" && text[at] === ")") {                     // step over a ")" that is already there
        const line = blank(text).split("\n")[text.slice(0, at).split("\n").length - 1];
        if (line.split("(").length <= line.split(")").length) { event.preventDefault(); box.setSelectionRange(at + 1, at + 1); return; }
      }
      if (key === "Tab" || key === " " || key === "(") {
        let made = expand(text, at, key, words);
        if (made) {
          event.preventDefault();
          put(made.from, made.to, made.insert);
          box.setSelectionRange(made.cursor, made.cursor);
          opened = box.value[made.cursor - 1] === "(" ? made.cursor : -1;
          return;
        }
      }
      if (key === "Tab") {
        event.preventDefault();
        const { start, found } = finish(text, at, words);
        if (found.length === 1) put(at, at, found[0].slice(start.length));
        else if (found.length) {
          let shared = found[0];
          for (const w of found) while (!w.startsWith(shared)) shared = shared.slice(0, -1);
          if (shared.length > start.length) put(at, at, shared.slice(start.length));
          hint.textContent = found.slice(0, 12).join("   ");
        } else put(at, at, "    ");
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

  const made = { colour, expand, finish, suggest, groups, attach };
  if (typeof module !== "undefined") module.exports = made;
  else root.HN = made;
})(this);
