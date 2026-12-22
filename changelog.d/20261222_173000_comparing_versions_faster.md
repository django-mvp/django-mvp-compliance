### Fixed

- Comparing two versions of a long document takes about half the time it did. Each element's
  words are now read once, rather than again for every element they are tried against, and the
  newer element's words are indexed once for all the older elements tried against it.
