# Graphify: Java resolver fixes + #5903

Bugs found in [Graphify-Labs/graphify](https://github.com/Graphify-Labs/graphify) `v8` @ `b2d70c5` (0.9.128) by testing two of its own CONTRIBUTING invariants against real repositories:

- **"Extraction must not depend on filesystem ordering"**: extract the same corpus in sorted, reversed and shuffled file order and diff the graphs.
- **An incremental `graphify update` should equal a fresh build**: edit one file, update, and compare with a clean build.

12 repos in 10 languages were checked (Python, Go, TS/JS, Java, Rust, Ruby, PHP, Kotlin, C#, Swift, plus every `tests/fixtures` dir). **Everything was deterministic except Java.**

| # | Bug | Impact (google/gson, 5.2k nodes) | Patch |
|---|---|---|---|
| 1 | Java same-package type references bind by **file order** | 98 wrong `EXTRACTED` edges (reversed order), 27 even in sorted order. With the patch: **0**, and an identical graph in any order | **Merged:** [#5998](https://github.com/Graphify-Labs/graphify/pull/5998), shipped in 0.9.130 |
| 2 | `graphify update` on a Java file parks imports of **unchanged internal classes** on external stubs | 12 phantom nodes, 13 wrong edges until a full rebuild. With the patch: 0 phantom nodes, 1 edge (static-import residual) | [`java-incremental-context.patch`](patches/java-incremental-context.patch) |
| 3 | #5903: retired OpenAI default, plus `temperature=0` sent to the gpt-6 reasoning-model replacement | Headless `openai` backend runs break on 2027-01-14 | [`5903-openai-default-model.patch`](patches/5903-openai-default-model.patch) (the default-model part overlaps open PR #5954; the `temperature` part does not) |
| 4 | Go: a file named after its type (`command.go`/`Command`) gets a different id after `graphify update` (variant of #5505) | the file node id flips between `command_go_command` and `command` on every update/full-build cycle (cobra: 11 edges) | no patch: design decision, see below |

All three patches apply cleanly to `v8` @ `b2d70c5` (`git apply --check`), are independent of each other, and include regression tests that **fail on v8 and pass with the patch**. With each patch, the full suite (~13.4k tests) shows only the 11 `tests/test_skillgen.py` failures that already fail on clean v8.

---

## 1. Java type references depend on file order

`graphify/extractors/resolution.py::_resolve_java_type_references` indexes every type-like node as `pkg.Label` with first-wins `setdefault`. Three kinds of node claim a package-level name that Java never gives them:

1. **anonymous classes**: `new Factory() {…}` is labelled after its base type (since #4139/#4140);
2. **nested types**: `Outer.Adapter` is keyed as `pkg.Adapter`;
3. **enum constants**: `MyEnum.A` (`case_of`) is keyed as `pkg.A`.

The file extracted first wins. On gson in reversed order, `GsonBuilder`, `Gson`, `CollectionTypeAdapterFactory` and others `implements/references` an anonymous `new TypeAdapterFactory() {…}` inside `GsonTest.testGetAdapter_Concurrency` (L189). The real `TypeAdapterFactory` interface then has **0 implementors**, so `affected TypeAdapterFactory` reports that nothing depends on it. Sorted order is wrong too, for example:

- `ReflectiveTypeAdapterFactory.RecordAdapter inherits CollectionTypeAdapterFactory.Adapter` (should be its own `ReflectiveTypeAdapterFactory.Adapter`)
- `JsonAdapterAnnotationOnClassesTest.B inherits CollectionTest.MyEnum.A` (an enum constant)

Minimal 4-file repro: [`repro/java-anonymous-class/`](repro/java-anonymous-class/).

**Fix** (resolver-only, no schema/cache bump):
- skip method-local types (anonymous/local classes) and enum constants;
- register nested types only as `pkg.Outer.Inner`;
- resolve a simple name through the enclosing types innermost-first (JLS §6.4.1); from inside an anonymous class, go through the class whose method declares it; then fall back to package level;
- with no match, the edge stays on its stub (fail-closed), as before.

On gson, every changed edge was checked by hand and is a correction. Tests: `tests/test_java_scoped_type_fqn.py`, 8 cases run in both file orders; 3 fail on v8.

## 2. Java incremental update loses internal imports

The Go resolver receives `resolution_context_nodes/edges` (the unchanged files' graph), but `_resolve_java_type_references` and `_resolve_jvm_references` do not. On `graphify update` their FQN index contains only the edited file. An `import app.util.B` with `B` unchanged therefore looks *proven external* (the #2504 path) and is parked on an FQN stub such as `app_util_b`.

```sh
mkdir -p p/src/app/util && cd p
printf 'package app;\nimport app.util.B;\nclass A { int a() { return new B().b(); } }\n' > src/app/A.java
printf 'package app.util;\npublic class B { public int b() { return 1; } }\n' > src/app/util/B.java
graphify update .
echo '// edit' >> src/app/A.java
graphify update .     # the fresh build has `A.java -imports-> B`; this run does not
```

**Fix:** pass the context (plus `root`, to read each context file's `package` line) into both resolvers and index those types next to the fresh ones. Stubs and the edges to repoint still come only from the fresh files. Test: `tests/test_java_incremental_context.py`.

Known residual: for `import static p.B.member;`, a full build adds a file-level `imports → B` edge in a later pass that the incremental run doesn't reproduce.

## 3. #5903: OpenAI default model

- `gpt-4.1-mini` → `gpt-6-luna`, the replacement OpenAI's deprecations page names. Pricing updated to $0.10 / $0.50 per 1M tokens.
- **Second bug:** `_model_requires_default_temperature` only matched `gpt-5*`, but `gpt-6-luna` is a reasoning model, so graphify would send it `temperature=0` (the #1191 failure mode). Now every `gpt-N` with N ≥ 5 omits temperature. Omitting it is always accepted.
- `prs.py`: the separate `openai` entry in `_TRIAGE_MODEL_DEFAULTS` is removed, so triage honours `OPENAI_MODEL` / `GRAPHIFY_OPENAI_MODEL` and the id lives in one place.
- Note: `gpt-5-mini` is not a safe replacement either; it shuts down on 2026-12-11.
- Not verified with a live OpenAI key.

## 4. Go file node id flips on incremental update (no patch)

```sh
printf 'module example.com/m\n\ngo 1.21\n' > go.mod
printf 'package m\n\ntype Command struct{ Name string }\n' > command.go
printf 'package m\n\nfunc NewRoot() *Command { return &Command{} }\n' > root.go
graphify update .                       # file node: command_go_command
echo '// edit' >> command.go && graphify update .   # file node: command
```

In a full build, every sibling that references `Command` mints a transient sourceless stub `command`, which collides with the file node id `command`. `_disambiguate_colliding_node_ids` then salts the source-backed file node too. The stubs are later rewired to the real type and never persisted, so an incremental run that extracts only `command.go` sees no collision. The `context_stub_ids` path (#5800) can't help: the stubs aren't stored, and it skips groups with a source-backed node.

The fix is a design call: either a transient stub shouldn't salt a source-backed node (CONTRIBUTING #2; this changes existing ids once), or the stub ids get persisted for incremental runs. That's why this one is a report, not a patch.

---

## Reproduce

```sh
git clone https://github.com/Graphify-Labs/graphify && cd graphify
git checkout b2d70c5 && uv sync --all-extras
git apply ../graphify-java-fixes/patches/java-scoped-type-fqn.patch
uv run pytest tests/test_java_scoped_type_fqn.py -q

# differential checks on any corpus (run from the graphify checkout)
uv run python ../graphify-java-fixes/scripts/orderdiff.py <corpus> .java <scratch_dir>
../graphify-java-fixes/scripts/incremental_check.sh <corpus> <file_to_edit> <scratch_dir>
```

Full tables: [`results/RESULTS.md`](results/RESULTS.md).

## Suggestion

The order-differential check (`scripts/orderdiff.py`, ~40 lines) costs nothing in API calls and would have caught bug 1 on a pinned real-world Java repo in CI. The incremental check catches bug 2 and the #5906 family.

Happy to open any of these as PRs against `v8`, split however you prefer.
