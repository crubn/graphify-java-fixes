package com.acme;

public class UpperFactory implements Factory {
  public Object create(String name) { return name.toUpperCase(); }
}
