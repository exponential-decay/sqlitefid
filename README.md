# sqlitefid

<!--markdownlint-disable-->

SQLite Abstraction of Format Identification Tools (DROID, Siegfried)

## History

* Separated code from https://github.com/exponential-decay/droid-siegfried-sqlite-analysis-engine.
* Has been a standalone app from the beginning but may have application for others isolated like this.
* Inspired by [Siegfried's](https://github.com/richardlehane/siegfried) use of namespaces to be generic enough for
a number of format identification tools.
* FIDO identification available but not parsing. Could be on its way but depends on demand.

## Siegfried fields

By default, sqlitefid skips unrecognized fields in Siegfried YAML file and
match records so that new fields do not interrupt an import. To check for
unexpected fields before replacing the output database, run

```sh
python sqlitefid.py --sf report.yaml --strict
```

This checks field names only. Known fields that sqlitefid does not store
(`full`, `URI`, and `permalink`) are accepted in both modes.

## License

GPLV3 because why not.
