# Contributing to Overthrow

This guide gets each team member from nothing to their own commits on GitHub. Each person builds one section of the site and commits it under their own name.

## Who builds what

| Member | Section | Starter file | Data it uses |
|---|---|---|---|
| [Your name] | Explorer and player profiles (done), joining the pages together | `site/index.html` | `site/data.json` |
| [Teammate 1] | Season races | `site/season-races.html` | `site/data/season_races.json`, `site/data.json` |
| [Teammate 2] | Records | `site/records.html` | `site/data.json`, `site/data/team_innings.json` |
| [Teammate 3] | Match replay | `site/match-replay.html` | `data/balls.parquet`, `data/matches.parquet` (queried with DuckDB-WASM) |

Each starter page already loads its data and shows a first table. The dashed box on each page lists what's left to build. Delete that box once your page is done.

## 1. One-time setup

Do this once per person.

1. Make a GitHub account if you don't have one.
2. Find your GitHub commit email: GitHub, then Settings, then Emails. Copy the address that ends in `@users.noreply.github.com`. Commits made with this email show up on your GitHub profile.
3. The repo owner adds you as a collaborator: on GitHub, the repo's Settings, then Collaborators, then Add people. Accept the invite from your email.
4. Install Git (https://git-scm.com/downloads) and Python 3 if they aren't installed already.

## 2. Get the code

**On your own laptop (best):**

```
git clone https://github.com/ndmgold/overthrow.git
cd overthrow
git config user.name "Your Name"
git config user.email "your-id@users.noreply.github.com"
```

The two `git config` lines apply to this repo only, so every commit you make here is under your name.

**On a shared laptop:** don't change the `git config` settings, because that would put everyone's commits under one name. Instead, add `--author` to every commit you make (step 4 below).

## 3. Run the site locally

From the `overthrow` folder:

```
python3 -m http.server 8000
```

Then open http://localhost:8000/site/ in your browser. The pages load their data with `fetch`, so they don't work if you double-click the HTML file. Press Ctrl+C in the terminal to stop the server.

## 4. Do your work on a branch

```
git checkout main
git pull
git checkout -b section/season-races
```

Use your own section name in the branch name (`section/records`, `section/match-replay`).

Make a small change, check it in the browser, then commit it. Commit often, with a message that says what changed:

```
git add site/season-races.html
git commit -m "Season races: add running totals for the top 10"
```

On a shared laptop, put your name on each commit:

```
git commit --author="Your Name <your-id@users.noreply.github.com>" -m "Season races: add running totals for the top 10"
```

Only commit work you did yourself, under your own name.

## 5. Push and open a pull request

```
git push -u origin section/season-races
```

On GitHub, click **Compare & pull request**. Write two or three lines on what the page does, then ask a teammate to review it.

## 6. Review and merge

The reviewer opens the pull request, checks the page locally (`git fetch`, then `git checkout section/season-races`, then run the site), and leaves comments or approves. Once it's approved, merge it on GitHub and delete the branch. Then everyone runs `git checkout main` and `git pull` to get the latest code.

## 7. Showing the work

These are useful in a presentation or review:

- `git log --oneline --graph --all` shows every commit and branch.
- `git shortlog -sne` lists commits per person.
- On GitHub, Insights then Contributors shows each person's commits over time.
- The Pull requests tab, with the Closed filter, shows each section's pull request and its review.

## Rebuilding the data files

```
python3 -I scripts/build_starter_data.py data site/data
python3 -I scripts/build_demo_data.py <ipl_combined.db> site/data.json
```

The first rebuilds the starter pages' data from the Parquet files in `data/`. The second needs the combined database, which isn't in the repo yet.
