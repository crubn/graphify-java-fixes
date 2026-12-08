package com.acme;

public class RegistryTest {
  public void testRegister() {
    new Registry().register(new Factory() {
      public Object create(String name) { return name; }
    });
  }
}
