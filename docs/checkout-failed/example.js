"use strict";
const zh = document.documentElement.lang === "zh-CN";
const tr = (en, cn) => (zh ? cn : en);
const variants = {
  original: [
    "Data/raw.csv",
    "data/report.csv",
    "src/CON.ts",
    "docs/intro:setup.md",
    "icons/café.svg",
    "icons/cafe\u0301.svg",
    "assets/tile.",
  ],
  fixed: [
    "input/raw.csv",
    "output/report.csv",
    "src/console.ts",
    "docs/intro-setup.md",
    "icons/cafe-light.svg",
    "icons/cafe-dark.svg",
    "assets/tile.png",
  ],
};
const labels = {
  collision: tr("Collision", "名称冲突"),
  device: tr("Device name", "保留设备名"),
  "invalid-character": tr("Invalid character", "非法字符"),
  "trailing-space-or-dot": tr("Trailing dot", "末尾有点"),
};
const select = document.querySelector("#os");
const tabs = document.querySelectorAll("button[data-version]");
const target = document.querySelector("#result");
function render() {
  const fixed =
    location.hash === "#fixed" ||
    (location.hash === "#steps" &&
      document
        .querySelector('[data-version="fixed"]')
        .getAttribute("aria-pressed") === "true");
  const key = fixed ? "fixed" : "original";
  document.querySelector(".language").hash = key;
  tabs.forEach((b) =>
    b.setAttribute("aria-pressed", String(b.dataset.version === key)),
  );
  const names = variants[key];
  const findings = PathReef.inspect(names, { target: select.value });
  const count = document.createElement("p");
  count.id = "total";
  count.textContent =
    findings.length +
    tr(" warnings", " 项警告") +
    " · " +
    names.length +
    tr(" paths", " 条路径");
  const list = document.createElement("ul");
  list.className = "files";
  for (const name of names) {
    const match = (path) =>
      path && (path === name || name.startsWith(path + "/"));
    const issue = findings.find((f) => match(f.path) || match(f.other));
    const li = document.createElement("li");
    const code = document.createElement("code");
    code.textContent = name;
    const text = document.createElement("small");
    text.textContent = issue ? labels[issue.kind] : tr("Clear", "未发现问题");
    if (issue) text.className = "issue";
    li.append(code, text);
    list.append(li);
  }
  target.replaceChildren(count, list);
}
tabs.forEach(
  (b) =>
    (b.onclick = () => {
      location.hash = b.dataset.version;
    }),
);
select.onchange = render;
window.addEventListener("hashchange", render);
render();
