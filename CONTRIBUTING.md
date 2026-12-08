# Contributing

## Report a wrong finding

A skill that reports something untrue is the bug we most want to hear about. Open a [wrong finding](https://github.com/agentfirsthq/agentic-seo-skills/issues/new?template=wrong-finding.yml) issue with the skill, the public URL, the finding as reported and what is actually true.

## Change or add a skill

1. Read [docs/authoring.md](docs/authoring.md) and [docs/design-rules.md](docs/design-rules.md).
2. One skill does one job. If the job overlaps an existing skill, extend that one.
3. Use free data first. A paid source is optional, priced before the call, and the skill still runs without it.
4. Put numbers in a script under the skill's `scripts/`, Python standard library only.
5. Edit `scripts/seo_fetch.py` only at the root, then run `python3 scripts/sync.py`.
6. List a new skill in `README.md` and in `.claude-plugin/marketplace.json`.
7. Run the checks:

   ```bash
   python3 scripts/sync.py
   python3 scripts/validate.py
   ```

8. Run the skill on a real server-rendered site and, if it reads HTML, a client-rendered one. Check every finding by hand and name the sites in the pull request.

## Style

English, imperative, short. Rules from Google or Bing link to their documentation; conventions say they are conventions. No marketing language, no emojis.
