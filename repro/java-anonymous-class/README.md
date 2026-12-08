# Repro: anonymous Java class hijacks a same-package interface

Four files, package `com.acme`. `RegistryTest.java` contains `new Factory() {…}`.

```sh
# from a graphify v8 checkout that sits next to this repo
cd graphify
uv run python ../graphify-java-fixes/scripts/orderdiff.py ../graphify-java-fixes/repro/java-anonymous-class .java /tmp/graphify-orderdiff
```

On `v8` @ b2d70c5 the reversed / shuffled order gives:

```
UpperFactory  -implements->  RegistryTest.testRegister.<anonymous Factory @L5>   EXTRACTED
Registry      -references->  RegistryTest.testRegister.<anonymous Factory @L5>   EXTRACTED
```

and the real `Factory` interface loses every implementor and reference.
With `patches/java-scoped-type-fqn.patch` all three orders give the same graph,
with every edge on `src/main/java/com/acme/Factory.java`.
