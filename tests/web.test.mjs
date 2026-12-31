import test from "node:test";
import assert from "node:assert/strict";
import "../docs/scan.js";

const { inspect, fetchTree, parseRepo } = globalThis.PathReef;

test("ZIP members distinguish duplicate files and implicit or explicit folders", () => {
  const paths = ["x/", "x", "a/b/c", "a", "a/d", "file", "file", "file"];
  for (const target of ["portable", "windows", "macos"]) {
    assert.deepEqual(inspect(paths, { archive: true, target }), [
      { kind: "duplicate-entry", path: "file" },
      { kind: "file-directory", path: "a" },
      { kind: "file-directory", path: "x" },
    ]);
  }
  assert.deepEqual(inspect(["src/", "src/x", "src/y", "docs/"], { archive: true }), []);
});

test("reconstructs directories and handles NFC conservatively", () => {
  const names = [
    "Readme",
    "README",
    "src/Foo/a",
    "src/foo/b",
    "café",
    "cafe\u0301",
  ];
  assert.equal(inspect(names).length, 3);
  assert.equal(inspect(names, { target: "windows" }).length, 2);
  assert.equal(
    inspect(["src/CON.txt", "README."], { target: "macos" }).length,
    0,
  );
  assert.deepEqual(inspect(["x", "x"]), []);
});

test("Windows aliases, trailing dots, reserved punctuation and literal newlines", () => {
  const kinds = inspect([
    "nul.txt",
    "com¹",
    "normal.",
    "a:b",
    "a\nb",
    "readme ",
  ]).map((i) => i.kind);
  assert.deepEqual(kinds.sort(), [
    "device",
    "device",
    "invalid-character",
    "invalid-character",
    "trailing-space-or-dot",
    "trailing-space-or-dot",
  ]);
});

test("length uses UTF-16 and counts one separator after the prefix", () => {
  assert.deepEqual(inspect(["🌊"], { limit: 5, prefix: "C:\\" }), []);
  assert.equal(inspect(["🌊a"], { limit: 5, prefix: "C:\\" })[0].units, 6);
  assert.equal(inspect(["../src/x"])[0].kind, "unsafe-path");
});

test("GitHub accepts only a repository pair", () => {
  assert.equal(parseRepo("https://github.com/org/project.git"), "org/project");
  for (const value of [
    "user/..",
    "org/project?secret",
    "https://example.com/a/b",
    "org/a/main",
    "github.com/foo/project",
    "https://github.com/me/proj#token",
  ]) {
    assert.throws(() => parseRepo(value));
  }
});

test("never label a truncated tree clean", async (t) => {
  t.mock.method(globalThis, "fetch", async (url, opts) => {
    assert.equal(
      url,
      "https://api.github.com/repos/org/project/git/trees/HEAD?recursive=1",
    );
    assert.equal(opts.credentials, "omit");
    return { ok: true, json: async () => ({ tree: [], truncated: true }) };
  });
  await assert.rejects(fetchTree("org/project"), /truncated/);
});

test("the remote parser only keeps terminal paths", async (t) => {
  t.mock.method(globalThis, "fetch", async () => ({
    ok: true,
    json: async () => ({
      tree: [
        { path: "src", type: "tree" },
        { path: "src/f", type: "blob" },
        { path: "submodule", type: "commit" },
      ],
      sha: "12ab",
    }),
  }));
  assert.deepEqual((await fetchTree("org/project")).paths, [
    "src/f",
    "submodule",
  ]);
});
