# The site of queve

What is served at <https://queve-ai.github.io/>.

| Address | What it is |
|---|---|
| `/` | The home, with the last report |
| `/engines-models/` | The page of the reports: the last edition, and the list of all |
| `/engines-models/latest/` | It opens the last edition, in the same place: `latest/#matrix` |
| `/engines-models/1.0/` | One edition. **It is frozen when it is announced:** from then on, a correction is a new edition. 1.0 is not frozen yet |
| `/engines-models/editions.json` | The list of editions, for a program |
| `/queve-nano/` | The documentation of [queve-nano](https://github.com/queve-ai/queve-nano). It is not here: its own repository serves it |

The report is made in [queve](https://github.com/queve-ai/queve), from its data. To publish an edition, in a pull request:

```bash
uv run python engines-models/site/build.py <folder>   # in queve, at the tag of the edition
python3 publish.py <folder>                           # here
```

`index.html`, `engines-models/index.html` and `engines-models/latest/` are written by `publish.py` from `templates/`: change those, and run it again without a folder.
Do not add a folder `queve-nano`.
