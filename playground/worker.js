/* Runs High Native away from the page, so a program can wait for an answer. */
const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.29.0/full/";
importScripts(PYODIDE + "pyodide.js");

let python, flag, bytes;
const LIMIT = 100000;                              // more output than this in one run freezes a page
let shown = 0;
const say = (type, more) => postMessage({ type, ...more });

function ask(question, secret) {
  python.runPython("import sys; sys.stdout.flush()");
  Atomics.store(flag, 0, 0);
  say("ask", { question, secret });
  Atomics.wait(flag, 0, 0);                       // sleeps until the page has an answer
  return new TextDecoder().decode(bytes.slice(0, flag[1]));
}

async function load(buffer) {
  flag = new Int32Array(buffer, 0, 2);
  bytes = new Uint8Array(buffer, 8);
  say("loading", { text: "Loading Python…" });
  python = await loadPyodide({ indexURL: PYODIDE });
  say("loading", { text: "Loading High Native…" });
  await python.loadPackage(["micropip", "regex", "ssl", "sqlite3", "tzdata"]);
  await python.pyimport("micropip").install("lark==1.2.2");
  const zip = await (await fetch("highnative.zip")).arrayBuffer();
  python.unpackArchive(zip, "zip", { extractDir: "/home/pyodide" });
  python.FS.mkdirTree("/home/pyodide/work");
  const decoder = new TextDecoder();
  const write = (b) => {
    if (shown < LIMIT) {
      const text = decoder.decode(b, { stream: true });
      shown += text.length;
      say("out", { text });
      if (shown >= LIMIT) say("out", { text: "\n\nThat is a lot of output, so the rest is hidden. Press Stop if it is still running.\n" });
    }
    return b.length;
  };
  const out = { isatty: true, write };
  python.setStdout(out);
  python.setStderr(out);
  say("ready");
}

function run({ files, name, mode, fresh }) {
  const work = "/home/pyodide/work";
  if (fresh) for (const f of python.FS.readdir(work)) if (f !== "." && f !== "..") python.FS.unlink(`${work}/${f}`);
  for (const [file, text] of Object.entries(files)) python.FS.writeFile(`${work}/${file}`, text);
  const runner = python.pyimport("runner");
  shown = 0;
  try {
    runner.run(work, name, mode, ask);
    python.runPython("import sys; sys.stdout.flush()");
  } catch (error) {
    say("out", { text: "\n" + error.message });
  }
  say("done");
}

onmessage = ({ data }) => {
  if (data.type === "load") load(data.buffer).catch((e) => say("failed", { text: e.message }));
  else run(data);
};
