/* Standalone, dependency-free path checks. Input is repository-relative, using /. */
(function (global) {
  "use strict";
  const device =
    /^(?:con|prn|aux|nul|conin\$|conout\$|com[1-9¹²³]|lpt[1-9¹²³]) *(?:\.|$)/i;
  const invalid = /[\x00-\x1f<>:"/\\|?*]/;
  const folded = (s) =>
    s.toLowerCase().replaceAll("ß", "ss").replaceAll("ς", "σ");
  const strip = (s) => s.replace(/[ .]+$/u, "");
  function normalized(name, target) {
    const key = folded(target === "macos" ? name : strip(name));
    return target === "windows" ? key : key.normalize("NFC");
  }
  function inspect(
    paths,
    { target = "portable", limit = 240, prefix = "", archive = false } = {},
  ) {
    const prefixLength = prefix ? prefix.replace(/[/\\]+$/u, "").length + 1 : 0;
    const windows = target !== "macos";
    // Preserve the original spelling for reports, but compare children of
    // equivalent parent folders together, even several levels down.
    const canonical = new Map(),
      siblings = new Map(),
      issues = [];
    const report = (kind, path, extra = {}) =>
      issues.push({ kind, path, ...extra });
    const files = new Set(),
      directories = new Set();
    if (archive) {
      const duplicates = new Set();
      for (const entry of paths) {
        if (entry.endsWith("/")) directories.add(entry.slice(0, -1));
        else if (files.has(entry)) duplicates.add(entry);
        else files.add(entry);
      }
      for (const path of [...duplicates].sort()) report("duplicate-entry", path);
      paths = [...files, ...directories];
    }
    for (const raw of [...new Set(paths)].sort()) {
      const parts = raw.split("/");
      if (
        parts.some((p) => !p || p === "." || p === "..") ||
        raw.includes("\0")
      ) {
        report("unsafe-path", raw);
        continue;
      }
      let parent = "";
      let parentKey = "";
      for (const name of parts) {
        const path = parent + name;
        if (archive && files.has(path) && (path !== raw || directories.has(path))) {
          report("file-directory", path);
          files.delete(path);
        }
        if (!canonical.has(path)) {
          const key = parentKey + "/" + normalized(name, target);
          if (!siblings.has(key)) siblings.set(key, path);
          const first = siblings.get(key);
          canonical.set(path, first);
          if (first !== path) report("collision", path, { other: first });
          if (windows) {
            if (device.test(name)) report("device", path);
            if (invalid.test(name)) report("invalid-character", path);
            if (strip(name) !== name) report("trailing-space-or-dot", path);
            if (name.length > 255)
              report("long-component", path, {
                units: name.length,
                limit: 255,
              });
            const units = path.length + prefixLength;
            if (units > limit) report("long-path", path, { units, limit });
          }
        }
        parentKey = canonical.get(path);
        parent = path + "/";
      }
    }
    return issues;
  }
  function newFindings(current, baseline) {
    // Match by both endpoints. A change in which alias sorts first must not
    // reintroduce an existing collision or conceal a new spelling.
    const aliases = new Set();
    const known = new Set();
    for (const issue of baseline) {
      if (issue.kind === "collision") {
        aliases.add(issue.path);
        aliases.add(issue.other);
      } else {
        known.add(issue.kind + ":" + issue.path);
      }
    }
    return current.filter((issue) =>
      issue.kind === "collision"
        ? !aliases.has(issue.path) || !aliases.has(issue.other)
        : !known.has(issue.kind + ":" + issue.path),
    );
  }
  function parseRepo(input) {
    const pair = input
      .trim()
      .replace(/^https:\/\/github\.com\//i, "")
      .replace(/\/$/, "")
      .replace(/\.git$/, "");
    if (
      !/^[a-z0-9][a-z0-9-]{0,38}\/[a-z0-9_.-]{1,100}$/i.test(pair) ||
      [".", ".."].includes(pair.split("/")[1])
    )
      throw Error("badRepo");
    return pair;
  }
  async function fetchTree(repo, signal) {
    const pair = parseRepo(repo);
    const response = await fetch(
      "https://api.github.com/repos/" + pair + "/git/trees/HEAD?recursive=1",
      {
        credentials: "omit",
        referrerPolicy: "no-referrer",
        signal,
        headers: { Accept: "application/vnd.github+json" },
      },
    );
    if ([403, 429].includes(response.status)) throw Error("rate");
    if (response.status === 404) throw Error("missing");
    if (!response.ok) throw Error("network");
    const data = await response.json();
    if (data.truncated || !Array.isArray(data.tree)) throw Error("truncated");
    const paths = data.tree.filter((e) => e.type !== "tree").map((e) => e.path);
    if (paths.some((p) => typeof p !== "string" || p.includes("\ufffd")))
      throw Error("encoding");
    return { paths, pair, sha: data.sha };
  }
  global.PathReef = { inspect, newFindings, parseRepo, fetchTree };
})(globalThis);
