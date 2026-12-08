package com.acme;

public class Registry {
  private Factory factory;

  public void register(Factory f) {
    this.factory = f;
  }
}
