"use strict";
const $ = (id) => document.getElementById(id);
const sample = [
  "README.md",
  "Readme.md",
  "src/CON.ts",
  "docs/intro:setup.md",
  "data/Report.csv",
  "Data/export.csv",
  "icons/café.svg",
  "icons/cafe\u0301.svg",
  "test/fixtures/example.",
  "src/main.ts",
];
const zh = {
  heading: "克隆之前，先查路径。",
  sub: "检查可能导致 Windows 和 macOS 检出失败的文件名。",
  cli: "命令行指南",
  source: "路径来源",
  example: "载入示例",
  paste: "粘贴路径",
  folder: "选文件夹",
  public: "公开 GitHub 仓库",
  scan: "扫描",
  request:
    "点击扫描后只向 api.github.com 请求目录树。无需登录，不获取文件内容。",
  clear: "清空",
  capture: "设为基准",
  resetBase: "结束对比",
  compared: "只看暂存区相对 HEAD 新增的警告。",
  target: "目标文件系统",
  both: "Windows + macOS",
  limit: "路径上限",
  root: "检出目录（可选）",
  private: "本地只分析路径，ZIP 不解压。",
  report: "扫描结果",
  copy: "复制报告",
  paths: "路径",
  collisions: "同名冲突",
  hazards: "其他风险",
  more: "显示更多",
  note: "结果为保守估计，实际行为取决于文件系统配置。",
  rules: "检测规则 ↗",
  install: "使用 Python 3.10+ 和 Git 安装。",
  before: "在检出前检查 Git 仓库。",
  staged: "检查 Git 索引中的文件名。",
  full: "查看完整说明 ↗",
};
const phrases = {
  demo: ["Example · Editable", "可编辑示例"],
  edit: ["One path per line, separated by /", "每行一条路径，目录用 / 分隔"],
  zipEdit: ["ZIP entries · End folders with /", "ZIP 条目 · 目录以 / 结尾"],
  issues: ["Findings", "问题列表"],
  added: ["New findings", "新增问题"],
  noNew: ["No new issues compared with the baseline.", "与基准相比，没有新增问题。"],
  compareTip: [
    "Edit or load another list. Only new findings appear in reports.",
    "编辑或载入另一份列表，报告只显示新增问题。",
  ],
  all: ["All types", "全部类型"],
  none: ["No issues found in these paths.", "这些路径未发现问题。"],
  empty: [
    "Paste paths or choose a folder to start.",
    "粘贴路径或选择文件夹开始检查。",
  ],
  copied: ["Markdown report copied", "已复制 Markdown 报告"],
  downloaded: [
    "Clipboard unavailable. Saved a Markdown file.",
    "无法访问剪贴板，已下载 Markdown 文件。",
  ],
  large: [
    "Too many or very long paths. Use the CLI for this tree.",
    "路径数量或长度超限，请改用命令行。",
  ],
  multiline: [
    "A filename contains a line break. Use the CLI with --zip or --ref.",
    "文件名含换行符，请改用命令行的 --zip 或 --ref。",
  ],
  zipError: [
    "Invalid or unsupported ZIP. Try pathreef --zip archive.zip.",
    "ZIP 无效或类型不受支持，请用命令行 pathreef --zip archive.zip。",
  ],
  network: [
    "Cannot reach GitHub. Try a local path list.",
    "无法连接 GitHub，请尝试本地路径列表。",
  ],
  missing: [
    "Public repository not found. Check the name and default branch.",
    "找不到公开仓库，请检查名称和默认分支。",
  ],
  rate: [
    "GitHub API limit or restriction. Use Code → Download ZIP on GitHub, then open the ZIP here.",
    "GitHub API 限流或访问受限。在 GitHub 选择 Code → Download ZIP，再用这里的 ZIP 按钮检查。",
  ],
  badRepo: [
    "Enter owner/repo or its full github.com URL.",
    "请输入 owner/repo 或完整的 github.com 仓库地址。",
  ],
  truncated: [
    "GitHub returned an incomplete tree. Use the CLI to scan it fully.",
    "GitHub 返回的目录树不完整，请使用命令行进行完整扫描。",
  ],
  encoding: [
    "Some paths could not be decoded. Use the CLI.",
    "部分路径无法解码，请使用命令行。",
  ],
  loading: ["Fetching…", "查询中…"],
  badLimit: [
    "Enter a path limit between 1 and 32767.",
    "路径上限应介于 1 到 32767。",
  ],
  waiting: [
    "Enter a public repository to check its default branch.",
    "输入公开仓库以检查默认分支。",
  ],
  toggle: ["Select an issue to see a fix.", "选择一个问题查看建议。"],
};
const kinds = {
  "duplicate-entry": [
    "Duplicate ZIP file",
    "ZIP 内文件重名",
    "Keep one file with this exact name when rebuilding the ZIP.",
    "重新打包时，同一路径只保留一个文件，避免解压时相互覆盖。",
  ],
  "file-directory": [
    "File and folder share a path",
    "文件和目录占用同一路径",
    "Rename the file or move the folder and its contents to another path.",
    "重命名文件，或将目录和其中的文件一起移到另一条路径。",
  ],
  collision: [
    "Name collision",
    "同名冲突",
    "Rename one path beyond a case-only or Unicode normalization change.",
    "更改其中一个名称，避免仅修改大小写或 Unicode 组合形式。",
  ],
  device: [
    "Reserved device name",
    "保留设备名",
    "Add a prefix such as file- before the reserved name. Changing the extension alone is insufficient.",
    "在保留名称前加上 file- 等前缀。只改扩展名仍有风险。",
  ],
  "invalid-character": [
    "Invalid character",
    "非法字符",
    "Replace Windows punctuation or control characters with a dash.",
    "把 Windows 不支持的标点或控制字符换成短横线。",
  ],
  "trailing-space-or-dot": [
    "Trailing dot or space",
    "末尾有点或空格",
    "Remove dots and spaces at the end of the component.",
    "去掉文件名末尾的点或空格。",
  ],
  "long-component": [
    "Long filename",
    "文件名过长",
    "Shorten this single component to 255 UTF-16 units or fewer.",
    "将单个名称缩到 255 个 UTF-16 单元以内。",
  ],
  "long-path": [
    "Path over limit",
    "路径超限",
    "Choose a shorter checkout root or shorten parent folders.",
    "使用更短的检出目录，或缩短上级目录名称。",
  ],
  "unsafe-path": [
    "Invalid relative path",
    "相对路径无效",
    "List only repository-relative paths using forward slashes.",
    "只输入仓库相对路径，用正斜线分隔。",
  ],
};
let lang = 0,
  issues = [],
  names = [],
  shown = 40,
  source = "demo",
  archive = false,
  mode = "paste",
  error = "";
let timer, debounce, active;
let baseline = null;
const txt = (key) => phrases[key][lang];
const labels = [...document.querySelectorAll("[data-t]")].map((node) => [
  node,
  node.textContent,
]);
function toast(message) {
  $("toast").textContent = message;
  $("toast").hidden = false;
  clearTimeout(timer);
  timer = setTimeout(() => ($("toast").hidden = true), 4100);
}
function language() {
  document.documentElement.lang = lang ? "zh-CN" : "en";
  $("lang").textContent = lang ? "English" : "中文";
  for (const [node, en] of labels)
    node.textContent = lang ? zh[node.dataset.t] : en;
  $("guide").ariaLabel = lang ? zh.cli : "CLI guide";
  $("download").title = $("download").ariaLabel = lang
    ? "下载 JSON"
    : "Download JSON";
  $("paths").ariaLabel = lang ? "仓库相对路径" : "Repository paths";
  $("prefix").ariaLabel = lang ? zh.root : "Checkout folder";
  $("filter").ariaLabel = lang ? "筛选" : "Filter issues";
  if (active) $("fetch").textContent = txt("loading");
  scan();
}
function switchMode(next) {
  if (active) active.abort();
  active = undefined;
  $("fetch").disabled = false;
  $("fetch").textContent = lang ? zh.scan : "Scan";
  mode = next;
  error = "";
  $("repoForm").hidden = next !== "git";
  $("local").hidden = next === "git";
  for (const key of ["paste", "git"])
    $(key).setAttribute("aria-pressed", String(key === next));
  scan();
}
function load(paths, origin, fromZip = false) {
  if (paths.some((p) => /[\r\n]/.test(p))) throw Error("multiline");
  if (excessive(paths)) throw Error("large");
  source = origin;
  archive = fromZip;
  $("paths").value = paths.join("\n");
  $("paths").scrollTop = 0;
  $("paths").scrollLeft = 0;
  switchMode("paste");
}
function excessive(paths) {
  let length = 0,
    parts = 0;
  if (paths.length > 50001) return true;
  for (const p of paths) {
    length += p.length + 1;
    parts += p.split("/").length;
    if (p.length > 4096 || length > 3000001 || parts > 500000) return true;
  }
  return paths.filter(Boolean).length > 50000;
}
function compare(current, options) {
  if (!baseline) return current;
  const key = JSON.stringify([options.target, options.limit, options.prefix]);
  if (key !== baseline.key) {
    baseline.issues = PathReef.inspect(baseline.names, {
      ...options,
      archive: baseline.archive,
    });
    baseline.key = key;
  }
  return PathReef.newFindings(current, baseline.issues);
}
function scan() {
  clearTimeout(debounce);
  const all = $("paths").value.split("\n");
  const tooLarge = excessive(all);
  const limit = $("limit").valueAsNumber;
  const target = $("target").value;
  const mac = target === "macos";
  $("limit").disabled = $("prefix").disabled = mac;
  $("advanced").setAttribute("aria-disabled", String(mac));
  $("origin").textContent =
    source === "edit" && archive
      ? txt("zipEdit")
      : source === "demo" || source === "edit" ? txt(source) : source;
  $("numbers").textContent = Array.from(
    { length: Math.min(50001, all.length) },
    (_, i) => i + 1,
  ).join("\n");
  $("numbers").scrollTop = $("paths").scrollTop;
  const reason =
    mode === "git"
      ? active
        ? "loading"
        : error || "waiting"
      : tooLarge
        ? "large"
        : !mac && (!Number.isInteger(limit) || limit < 1 || limit > 32767)
          ? "badLimit"
          : "";
  names = reason ? [] : all.filter(Boolean);
  const options = { archive, target, limit, prefix: $("prefix").value };
  const current = PathReef.inspect(names, options);
  issues = names.length ? compare(current, options) : [];
  $("capture").hidden = !!baseline;
  $("capture").disabled = !names.length;
  $("comparison").hidden = !baseline;
  if (baseline) {
    const size = baseline.names.length.toLocaleString("en-US");
    const hidden = current.length - issues.length;
    $("baseTitle").textContent = lang ? `基准 · ${size} 条路径` : `Baseline · ${size} paths`;
    $("baseNote").textContent = txt("compareTip") + (hidden
      ? (lang ? ` 已隐藏 ${hidden} 项已有问题。` : ` Existing findings hidden: ${hidden}.`)
      : "");
  }
  const count = issues.filter((i) =>
    ["collision", "duplicate-entry", "file-directory"].includes(i.kind),
  ).length;
  for (const [id, value] of [
    ["total", names.length],
    ["collision", count],
    ["other", issues.length - count],
  ]) {
    $(id).textContent = value.toLocaleString("en-US");
    $(id).classList.toggle("ok", value === 0);
  }
  $("copy").disabled = $("download").disabled = !names.length;
  $("summary").textContent = txt(baseline ? "added" : "issues") + " · " + issues.length;
  const filter = $("filter");
  const prev = filter.value;
  filter.replaceChildren(new Option(txt("all"), "all"));
  for (const key of new Set(issues.map((i) => i.kind)))
    filter.add(new Option(kinds[key][lang], key));
  if ([...filter.options].some((o) => o.value === prev)) filter.value = prev;
  filter.disabled = !issues.length;
  shown = 40;
  renderRows(reason);
}
function elem(tag, text, cls) {
  const el = document.createElement(tag);
  el.textContent = text;
  if (cls) el.className = cls;
  return el;
}
function label(i) {
  const show = (path) => path.replace(/ +$/u, (end) => "␠".repeat(end.length));
  return (
    show(i.path) +
    (i.other ? "  ↔  " + show(i.other) : "") +
    (i.units ? "  ·  " + i.units + " / " + i.limit : "")
  );
}
function sourceLines(issue, links) {
  const editor = $("paths");
  const text = editor.value;
  const lines = text.split("\n");
  const first = (path) => lines.findIndex((s) => s === path || s.startsWith(path + "/"));
  const exact = lines.indexOf(issue.path);
  let indices;
  if (issue.kind === "duplicate-entry") {
    indices = [exact, lines.indexOf(issue.path, exact + 1)];
  } else if (issue.kind === "file-directory") {
    indices = [exact, lines.findIndex((s) => s.startsWith(issue.path + "/"))];
  } else {
    indices = [first(issue.path)];
    if (issue.other) indices.push(first(issue.other));
  }
  const height = parseFloat(getComputedStyle(editor).lineHeight);
  const reveal = (i) => {
    editor.scrollTop = Math.max(0, i * height - 60);
    editor.scrollLeft = 0;
  };
  links.replaceChildren();
  for (const index of indices) {
    if (index < 0) continue;
    if (!links.childElementCount) reveal(index);
    const jump = elem("button", lang ? `第 ${index + 1} 行` : `Line ${index + 1}`);
    jump.onclick = () => {
      if (editor.value !== text) return scan();
      let start = 0;
      for (let i = 0; i < index; i++) start += lines[i].length + 1;
      editor.focus();
      editor.setSelectionRange(start, start + lines[index].length);
      reveal(index);
    };
    links.append(jump);
  }
}
function renderRows(reason) {
  const rows = $("rows");
  rows.replaceChildren();
  const type = $("filter").value;
  const selected = issues.filter((i) => type === "all" || i.kind === type);
  $("more").parentElement.hidden = selected.length <= shown;
  if (!selected.length) {
    const msg = elem(
      "div",
      txt(reason || (!names.length ? "empty" : baseline ? "noNew" : "none")),
      "empty",
    );
    if (names.length && !reason) {
      const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
      svg.innerHTML = '<use href="#i-check"/>';
      msg.prepend(svg);
    }
    rows.append(msg);
    return;
  }
  for (const issue of selected.slice(0, shown)) {
    const row = document.createElement("div");
    row.className = "finding";
    row.setAttribute("role", "button");
    row.tabIndex = 0;
    row.setAttribute("aria-expanded", "false");
    const isPair = issue.kind === "collision";
    const info = elem("div", "");
    const hint = elem("p", kinds[issue.kind][lang + 2]);
    if (
      isPair &&
      issue.path.normalize("NFC") === issue.other.normalize("NFC")
    ) {
      const codes = (path) =>
        Array.from(
          path.split("/").pop(),
          (char) =>
            "U+" +
            char.codePointAt(0).toString(16).padStart(4, "0").toUpperCase(),
        ).join(" ");
      hint.append(
        elem("br", ""),
        elem("code", codes(issue.path) + " ↔ " + codes(issue.other)),
      );
    }
    hint.hidden = true;
    info.append(
      elem("b", kinds[issue.kind][lang]),
      elem("code", label(issue)),
      hint,
    );
    row.append(
      elem("span", isPair ? "⇄" : "!", isPair ? "kind" : "kind alt"),
      info,
      elem("span", "›", "arrow"),
    );
    const links = elem("div", "", "source-lines");
    links.hidden = true;
    row.onclick = () => {
      hint.hidden = !hint.hidden;
      row.setAttribute("aria-expanded", String(!hint.hidden));
      links.hidden = hint.hidden;
      if (!hint.hidden) sourceLines(issue, links);
      else links.replaceChildren();
    };
    row.onkeydown = (event) => {
      if (["Enter", " "].includes(event.key)) {
        event.preventDefault();
        row.click();
      }
    };
    rows.append(row, links);
  }
}
function save(text, extension) {
  const url = URL.createObjectURL(
    new Blob([text], { type: "text/plain;charset=utf-8" }),
  );
  const a = document.createElement("a");
  a.href = url;
  a.download = "pathreef." + extension;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
$("paths").onscroll = () => ($("numbers").scrollTop = $("paths").scrollTop);
$("paths").oninput = () => {
  source = "edit";
  clearTimeout(debounce);
  $("capture").disabled = $("copy").disabled = $("download").disabled = true;
  debounce = setTimeout(scan, 110);
};
$("target").onchange = $("prefix").oninput = $("limit").oninput = scan;
$("paste").onclick = () => {
  switchMode("paste");
  $("paths").focus();
};
$("git").onclick = () => {
  switchMode("git");
  $("repo").focus();
};
$("folder").onclick = () => {
  if (!("webkitdirectory" in $("files"))) {
    toast(txt("edit"));
    return;
  }
  $("files").click();
};
$("zip").onclick = () => $("archive").click();
$("archive").onchange = async (event) => {
  const file = event.target.files[0];
  event.target.value = "";
  if (!file) return;
  $("zip").disabled = true;
  try {
    const paths = await readZipNames(file);
    load(paths, file.name, true);
  } catch (e) {
    const code = ["encoding", "large", "multiline"].includes(e.message)
      ? e.message
      : "zipError";
    load([], "edit");
    toast(txt(code));
  } finally {
    $("zip").disabled = false;
  }
};
$("files").onchange = (event) => {
  const files = [...event.target.files];
  event.target.value = "";
  if (!files.length) return;
  const paths = files
    .map((f) => f.webkitRelativePath.split("/").slice(1).join("/"))
    .filter((path) => path && !path.split("/").includes(".git"));
  try {
    load(paths, files[0].webkitRelativePath.split("/")[0]);
  } catch (e) {
    toast(txt(e.message));
  }
};
$("fetch").onclick = async () => {
  if (active) return;
  const controller = new AbortController();
  active = controller;
  const timeout = setTimeout(() => controller.abort(), 20000);
  $("fetch").disabled = true;
  $("fetch").textContent = txt("loading");
  scan();
  try {
    const { paths, pair, sha } = await PathReef.fetchTree(
      $("repo").value,
      controller.signal,
    );
    if (controller === active) load(paths, pair + " @ " + sha.slice(0, 7));
  } catch (e) {
    if (controller === active) {
      active = undefined;
      error = Object.hasOwn(phrases, e.message) ? e.message : "network";
      $("fetch").disabled = false;
      $("fetch").textContent = lang ? zh.scan : "Scan";
      scan();
    }
  } finally {
    clearTimeout(timeout);
  }
};
$("repo").onkeydown = (e) => {
  if (e.key === "Enter") $("fetch").click();
};
$("lang").onclick = () => {
  lang = 1 - lang;
  language();
};
$("guide").onclick = () => $("instructions").showModal();
$("close").onclick = () => $("instructions").close();
$("capture").onclick = () => {
  if (!names.length || baseline) return;
  // scan() replaces names on every change. Retain the original list in this tab only.
  baseline = { names, archive };
  $("filter").value = "all";
  scan();
  $("paths").focus();
};
$("resetBase").onclick = () => {
  baseline = null;
  $("filter").value = "all";
  scan();
  if (mode === "git") $("repo").focus();
  else $("paths").focus();
};
$("clear").onclick = () => {
  baseline = null;
  load([], "edit");
  $("paths").focus();
};
$("demo").onclick = () => {
  baseline = null;
  $("target").value = "portable";
  $("limit").value = "240";
  $("prefix").value = "";
  $("filter").value = "all";
  load(sample, "demo");
};
$("filter").onchange = () => {
  shown = 40;
  renderRows();
};
$("more").onclick = () => {
  shown += 40;
  renderRows();
};
$("download").onclick = () =>
  save(JSON.stringify(issues, null, 2) + "\n", "json");
$("copy").onclick = async () => {
  const report = [
    "## PathReef · " + $("target").value,
    "",
    names.length +
      " " +
      (lang ? zh.paths : "paths") +
      " · " +
      issues.length +
      " " +
      txt(baseline ? "added" : "issues"),
    "",
  ];
  for (const issue of issues)
    report.push(
      "    " + issue.kind + " " + label(issue),
      "",
      kinds[issue.kind][lang + 2],
      "",
    );
  const md = report.join("\n");
  try {
    await navigator.clipboard.writeText(md);
    toast(txt("copied"));
  } catch {
    save(md, "md");
    toast(txt("downloaded"));
  }
};
lang = new URLSearchParams(location.search).get("lang") === "zh" ? 1 : 0;
load(sample, "demo");
language();
