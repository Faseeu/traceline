# Report sources

The `.docx` in `public/` is generated, not hand-edited.

```
python -m venv /tmp/dv && /tmp/dv/bin/pip install python-docx matplotlib
/tmp/dv/bin/python figs.py     # figures -> figs/
/tmp/dv/bin/python build.py    # -> ../public/traceline-report.docx
```

`content.py` and `content2.py` hold the prose as blocks; `build.py` holds the styling.
Change the text there and rebuild, or the next build will overwrite your edits.
