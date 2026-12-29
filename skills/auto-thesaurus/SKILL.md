---
name: auto-thesaurus
description: >-
  Use when the user wants to find repeated or overused words in a piece of
  writing, get synonym suggestions for words in a text, check a draft for
  accidental repetition, be shown other words they could use for a word they
  have written, or produce seeded, replayable word-level variations of a text.
  Runs the owner's local, offline auto-thesaurus tool (repo at
  `$AUTO_THESAURUS_DIR`, see setup below) from any folder, and files reports
  into its reports/ folder when a suggestion or behavior looks wrong.
---

# Auto-thesaurus

Setup: clone https://github.com/rhedak/auto-thesaurus and export its path as `AUTO_THESAURUS_DIR` (for example `export AUTO_THESAURUS_DIR=~/git/auto-thesaurus`).

A local, offline, deterministic thesaurus tool (no LLM, no network) that lives
at `$AUTO_THESAURUS_DIR`. It finds the words in a text that have
synonyms, tags each word's part of speech, and offers alternatives from the
fitting senses, most frequent sense first. Two modes with different jobs:

- **Manual** (`--mode manual`): a writer's assistant, interactive. With
  `--repeats` it asks only about words repeated within 50 words (inflections
  count) and stock intensifiers like "very", and says why each was flagged.
- **Auto** (default): seeded variation. Replaces about 15% of candidates,
  only with alternatives that keep the word's ending, and replays exactly
  from `--seed`. It is not a way to improve finished prose: on a literary
  chapter most of its edits were wrong senses or wrong register.
- **The entropy pass** (`--propose` / `--apply`): a handful of random
  one-word swaps to look at, and the ones worth keeping applied. It is for
  finding a word the writer would not have reached for, not for making the
  text better. You are the judge; the tool has no model in it.

The repo's `README.md` is the full reference; read it when a flag or behavior
here is not enough.

## Running it from any folder

```bash
uv run -q --project $AUTO_THESAURUS_DIR auto-thesaurus [flags] --file draft.md
```

`--project` points uv at the tool while keeping the current folder, so
relative paths (`--file draft.md`, `--out draft.v2.md`) resolve where you are. A uv
warning that `VIRTUAL_ENV` does not match the project is harmless.

Useful flags:

| Flag | Meaning |
| --- | --- |
| `--list` | Print candidates and their alternatives, no rewrite. Non-interactive. |
| `--repeats` | With `--list` or manual mode: only repeated and overused words, each with its reason. |
| `--ignore a,b,c` | Never touch these words (and their regular forms): a story's motifs, names, deliberate refrains. Repeatable. |
| `--ignore-file PATH` | Read an ignore file: words (commas, spaces or lines; `#` comments) and rejected flags. Repeatable, combines with `--ignore`. |
| `--snippets` | With `--list`: end each line with `@ <ignore-file line>` that would reject that flag. |
| `--window N` | Words either side that count as a repeat (default 50). |
| `--no-phrases` | With `--repeats`, phrases repeated within 100 words ("tied off", "before anyone") are flagged by default, on the phrase's first word; this turns that off. |
| `--seed N`, `--density F`, `--consistent` | Auto mode: replay seed, share replaced (default 0.15), same fate for every occurrence of a word. |
| `--text "..."` | Input as an argument instead of stdin. |
| `--file PATH` | Read the text from a file; its section of the ignore file applies. Use it for any real file. |
| `--propose N` | Print N random one-word edits as JSON on stdout instead of rewriting. The entropy pass. |
| `--fresh` | With `--propose`: leave out alternatives the text already uses somewhere. |
| `--apply FILE` | Rewrite with exactly the proposals in that JSON file; refuses if the text moved on, a replacement is not one word, or two proposals overlap. |

stdout carries only the product (the rewritten text, or the `--list`
lines); prompts, the `word -> word` edit log and counts go to stderr.

`--list` lines look like this: senses are separated by ` | `, most frequent
sense first, most common words first within a sense, and the reason comes
last in brackets. A note in parentheses ("its most common noun sense has no
single-word synonyms") means the alternatives come from a rarer sense, which
is usually not the one meant: treat them with suspicion. Common light words ("back", "came", "one", "then") have no
alternatives and are only flagged in a run of three or more; words whose
only fitting senses are rare ones ("only rare senses offer synonyms") are
flagged on a plain repeat but offer nothing either. The fix in both cases is
a rephrase, which is the user's call.

```
house -> home, family, household, menage | theatre, theater | firm  [used 2 times within 50 words, nearest 4 words away]
very -> really, real, rattling  [often overused]
back -> (no alternatives)  [used 3 times within 50 words, nearest 22 words away; no alternatives, rephrase if accidental]
```

## How to use it as an agent

1. **Manual mode needs a person at a terminal.** It prompts on stderr and
   reads answers from the terminal, so do not drive it through `run_command` or
   a shell tool. Run `--list --repeats` yourself instead, then go through the
   flags with the user, or hand them the manual command to run in their own
   terminal.
2. **Look for an ignore file, then ask for the motifs.** In careful prose most
   repeats are deliberate: motifs, refrains, rhetoric ("Older than the guild.
   Older than tallow."), dialogue voice. A writing project keeps its list as
   `.thesaurus-ignore`, in the text's folder or a parent up to the repo root;
   if one exists, pass it with `--ignore-file` and say so. If none exists, ask
   the user which words are deliberate, or propose a list from the flags, and
   offer to save the agreed list as `.thesaurus-ignore` (one line per group,
   `#` for comments) so the next run starts from it. Expect maybe one prompt
   in three to point at a real accident even then; that is normal.
3. **Record the flags the user keeps.** An ignore file also holds single
   rejected flags, one per line, as `word: snippet with the [word] in
   brackets`; that instance is then never flagged again. Kept flags belong to
   one text, so they go in that file's section: a `[path]` header, relative
   to the ignore file's folder (`[chapters/ch02_the_way_back.md]`), and the
   tool must read the text with `--file` for the section to apply. Run
   `--list --repeats --snippets --ignore-file .thesaurus-ignore --file <text>`
   to get the exact lines (after ` @ `). When the user decides a flag is
   deliberate, append its line at the end of that file's section (create the
   header if it is missing) under a dated comment; only after they agree, and
   never for flags they have not seen. Motif words shared by every text go
   above the first header. A line that no longer matches (its sentence was
   rewritten) is reported on stderr; tell the user and offer to remove it. A pass is done when the chapter lists no
   flags: each was fixed in the text or recorded as kept.
4. **Judge each flag against the text, not the tool.** Read the sentence
   around it. Say plainly when a flag is noise or when none of the offered
   alternatives fit, and suggest a rephrase only if the user wants one. The
   tool offers single words only; it never rewrites a phrase.
5. **Never run auto mode over someone's writing and hand it back as an
   improvement.** Use it only when the user asks for variations, and show the
   edit log with it. The entropy pass is the one to reach for when they want
   other words to choose from; it is still not a way to make the text better.
6. **Do not edit the tool's repo from another session.** The only thing to
   write there is a report (below). Changes to the tool happen in a session
   opened in its repo.
7. **Keep private text private.** Do not copy the user's text into the tool's
   repo, except the one or two sentences a report needs.

## The entropy pass

Use it when the user wants other words to choose from, wants to be surprised,
or asks what they could say instead. Do not use it to "improve" someone's
prose: the tool's raw edits are wrong most of the time on literary writing, and
your judgement only makes the wrong ones rarer, not the good ones more common.
The value is a word the writer would not have reached for.

One round is one `--propose` call, your reading of it, and one `--apply`:

1. **Propose.** `--propose 6 --seed N --file <text>`, plus
   `--ignore-file` and `--file` as everywhere else. Six is a good round: enough
   to be worth a call, few enough to read properly. Vary the seed each round, or
   the same words come back. Write the JSON to a scratch file outside the
   writing project with `--out $TMPDIR/round.json` (or the conversation scratch
   directory), never into the tool's repo.
2. **Read each one.** Every proposal carries `start`, `end`, `original`,
   `replacement`, the `pos` and `rank` of the sense it came from, and the
   sentence as `before` and `after` with the one changed word in brackets. Read
   the `after`, in the text, not the pair of words.
3. **Decide, and say why in one line.** Keep a proposal only when the new
   word means what the sentence means, matches its register, and is the word
   this writer would not mind finding there. If you cannot say in one line why
   an edit is fine, reject it. Do not pad the kept ones with praise to look
   thorough. Reject in these cases:
   - the sense is wrong (the word changes what the sentence says, or shifts
     the meaning sideways: "part" -> "region" in "the better part of an hour");
   - the part of speech or the sense rank makes you doubt it (`rank` 2 is where
     the mistakes live);
   - the register is off (a plainer or grander word than the sentence's, a
     dated one, a joke);
   - the swap leaves the sentence ungrammatical even though the word fits. The
     breakage is in what the swap drops from around it, and `after` is where
     you see it: "in the gentle voice workforce used before such things"
     (a collective noun for a count noun loses the verb), "for the initial
     time all year" (`initial` is an adjective, `first` is the noun);
   - it collides with something else in the text, or the rhythm of the
     sentence suffers;
   - the word is inside a quote you are reproducing verbatim, or a name. The
     tool does not skip those (it does skip Markdown headings, URLs, email
     addresses and inline code), and they are never worth changing. The same
     goes for a title that is not a `#` heading, and for a common noun
     capitalized mid-sentence: that is either a name or a stray capital, and
     either way not yours to swap. Do mention a stray capital to the author, it is often the
     most useful thing a round turned up.

   Before you settle, read the round as a whole: reject a proposal whose
   phrase another proposal in the same round already touches, so the author is
   not shown two versions of one phrase to choose between.
4. **Apply the kept ones.** Write them to a file (the proposals you kept, plus
   a `verdict` and a `why` if you like; the tool ignores keys it does not know)
   and run `--apply <file> --file <text> --out <text.new>`. The offsets are
   positions in the text, so apply against the same file you proposed from. If
   it refuses because the text moved, propose again; never edit the offsets by
   hand. It also refuses a `replacement` that is not one word and two
   proposals on the same span; a proposal listed twice counts once.
5. **Show the author and stop.** Give them the edit list, what you kept and
   why in a line each, and the path of the new file. Let them take from it.
   Applying twenty edits they have not read is the failure mode here, so keep a
   round to what you would defend, and never write over their file: `--out` a
   new one and say so.
6. **Record the rejects and the keeps.** Each swap the round decided goes into
   the project's `.thesaurus-ignore` as an instance line in the text's section,
   the same format as item 3 of "How to use it as an agent": `word: the
   sentence with the [word] in brackets`. That spot is then never proposed
   again, whatever alternative comes up for it next time, and later rounds
   drift toward words the writer has not already decided on.
   - A reject is recorded as the original word.
   - A keep is recorded as the new word, at its place in the updated text.
     Without it a later round offers the swap back ("Farther" -> "Further"
     after "Further" -> "Farther") and a synonym pair can flip every round.
     Recording the original does nothing, since that word is gone.
   - A keep the author did not take into their text counts as a reject.

   Record against the text as it now reads, after the author has taken what
   they want from the round. Build the lines with the tool, not by hand: it
   matches on the exact sentence, so a paraphrased snippet silently never
   matches. `--list --snippets` only produces lines for repeat flags, not for
   these, so use the library, with the proposals file of the round and each
   proposal's position in it (0 for the first):

   ```bash
   uv run -q --project $AUTO_THESAURUS_DIR python - <<'PY'
   import json
   from auto_thesaurus import ignore
   from auto_thesaurus.finder import tokenize

   text = open("<text as it now reads>", encoding="utf-8").read()
   path = "<text's folder>/.thesaurus-ignore"
   section = ignore.load(path).section_for("<text>")
   proposals = json.load(open("<proposals.json>"))
   kept, rejected = {1, 4}, {0, 2, 3, 5}  # positions in the proposals file

   # A keep moves every later word by its change in length (and by one more
   # when it flips an "a"/"an"), so look for each word nearest where it should be.
   tokens, shift, found = tokenize(text), 0, {}
   for n, p in enumerate(proposals):
       word = p["replacement"] if n in kept else p["original"]
       near = p["start"] + shift
       found[n] = min((t for t in tokens if t.text == word), key=lambda t: abs(t.start - near))
       if n in kept:
           shift += len(p["replacement"]) - len(p["original"])
   for group in (rejected, kept):
       for n in sorted(group):
           ignore.append(path, ignore.instance_for(text, found[n]), section=section)
   PY
   ```

   `append` puts each line at the end of the right section, creating the header
   if the file has none for that text. The rejects go in first and the keeps
   after them; put a dated `# entropy rejects, <date>` comment above the first
   block and `# entropy keeps, <date>` above the second, so the two stay apart
   when someone reads the file. Tell the user what you recorded and where. Ask
   before writing to the file.

Stop after a round or two unless the writer asks for more. A round that keeps
nothing is a normal outcome and worth saying so plainly. When `--propose`
prints `[]` and says every word is covered by the ignore list, the pass over
that text is finished: say so, and do not spend more seeds on it. A chapter of
about 2,000 words runs dry after some 60 rounds, and a second pass over one
rarely turns up a keep.

## Reporting problems

When something looks wrong, write a report as the README's "Reporting
problems" section describes: one file per problem at
`$AUTO_THESAURUS_DIR/reports/YYYY-MM-DD-short-slug.md`, never
overwriting an existing one. Worth a report: an offensive or junk suggestion,
a wrong sense or part of speech, a broken rewrite, a nonsensical flag or a
missed repeat, a crash, or anything but the product on stdout. Use the
README's template, include the exact command and output and the commit
(`git -C $AUTO_THESAURUS_DIR rev-parse --short HEAD`), and keep
the input to the smallest excerpt that shows the problem. Tell the user you
filed it and where.
