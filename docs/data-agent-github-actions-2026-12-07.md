# Data agent: building and deploying with GitHub Actions

Written 2026-12-07. It continues `docs/data-agent-kubernetes-deploy-2026-11-26.md`, which this
text calls "the deploy guide".

Changed 2026-12-08, twice:

- The results of Checks 9 to 11 are filled in.
- The order is turned around, as you asked: a build goes to **production first**. `Publish`
  starts only with its button, builds the branch you choose, and writes the tag into the
  production settings file. Stage gets the same version afterwards with a second button,
  `Copy production to stage`. Parts F to H are written anew for that, and there is no Part I
  any more. Gone from the text and from the files: the start of `Publish` on every push to
  `master`, the button `Promote to production`, and stage syncing by itself.

Changed 2026-12-09, after the first try of F3:

- The run stopped in "Build the image": the registry refused to hand out the base image
  `python:3.13.13`. What that means and what to change is in the new step
  [F2a](#f2a-change-the-first-line-of-the-dockerfile). The first line of the `Dockerfile`
  changes in the three Python repos. Nothing else changes.
- The same run answered Check 10: the backend repo gets a build machine, and the four
  ready-made steps are allowed.
- That first try built the branch `feat/auth-admin-satge`, not `master`. So the line has to
  change on that branch and on `master`. F2a has the six steps.
- New section for a branch that stage should run and production should not:
  [A branch that should run on stage only](#a-branch-that-should-run-on-stage-only).
- F3 now says when `Re-run jobs` is right and when a new run with `Run workflow` is needed.
- [If something goes wrong](#if-something-goes-wrong) has a row for the message about Xray.

**Where this starts from.** On 2026-12-07 you told me that everything is deployed to
production and works, and you showed me the folder `deploy/argocd/` of the company repo. What
I took from it:

- Production runs backend `2026.12.07-f95e755` and frontend `2026.12.07-d191b68`. Its
  forwarding rule is switched on, so `https://dice.gtrai.sec.samsung.net/data-agent` is served
  by the cluster.
- Stage still has the four tags of 2026-12-02. Production is newer than stage today. Part H
  brings stage up to date.
- Both Argo CD Applications are synced by hand. That stays so.
- Every pod is tied to the node `gpu08`.

**The step names continue the deploy guide.** Its parts are A to D and its checks are 1 to 8.
This guide has parts E to H and checks 9 to 12. A name like "F3" then means one step only,
whichever guide you have open.

No key, token or password is written here. Where one is needed, the text says where it comes
from.

## Contents

- [The short version](#the-short-version)
- [How the pieces work together](#how-the-pieces-work-together)
- [Words used](#words-used)
- [How the defect agent does it, and what the data agent copies](#how-the-defect-agent-does-it-and-what-the-data-agent-copies)
- [What you do today and what you will do](#what-you-do-today-and-what-you-will-do)
- [All names in one place](#all-names-in-one-place)
- [Decisions I made, and why](#decisions-i-made-and-why)
- [Before you start: four checks](#before-you-start-four-checks)
- [Part E: the keys](#part-e-the-keys)
- [Part F: the backend repo](#part-f-the-backend-repo)
- [Part G: the other three repos](#part-g-the-other-three-repos)
- [Part H: stage with one button](#part-h-stage-with-one-button)
- [Later: everyday use](#later-everyday-use)
- [If something goes wrong](#if-something-goes-wrong)
- [What I could not check from here](#what-i-could-not-check-from-here)
- [What is still open after this](#what-is-still-open-after-this)
- [Appendix: every file](#appendix-every-file)

---

## The short version

Today a new version costs you a login on `10.240.35.180`, a `git pull`, four or five pieces of
commands, and an edit of a file on `master`, followed by a Sync. After this guide it is:

1. You push your code to the company repo of that program. Any branch.
2. You press one button in that repo: tab "Actions", `Publish`, `Run workflow`. Its box asks
   which branch to build.
3. GitHub builds the image from that branch, pushes it to the registry and writes the new tag
   into the **production** settings file. You do nothing in this step.
4. You press `SYNC` on `data-agent-prod` in Argo CD. Production runs the new version.
5. When stage should have the same version: a second button, `Copy production to stage`, and
   `SYNC` on `data-agent-stage`.

The server `10.240.35.180` is not needed for a new version any more, and you no longer edit
`master` by hand for one.

**Each program is deployed from its own repo.** The frontend from the frontend repo, the
backend from the backend repo, each MCP server from its own repo. Every one of the four has
its own `Publish` button ([Which repo has which button](#which-repo-has-which-button)).

**A push builds nothing and deploys nothing.** Only the button does, and the button asks
which branch.

**Production comes first, so a version is not tried on stage before.** What protects
production is this: the button changes one line in Git and nothing in the cluster.
Production changes when you press `SYNC`, after `DIFF` has shown you what will change. And
the version before is one edit away ([Going back](#going-back)).

**Will it be difficult?** No. The work is small:

- six small text files, put into four repos,
- three keys, stored in each of the four repos. You did that on 2026-12-08.

All six files are written. They are in this repo, in `deploy/ci/` and `deploy/github-actions/`,
and in full in the [appendix](#appendix-every-file). No program code changes. In the
`Dockerfile` of the three Python repos one line changes, the first
([F2a](#f2a-change-the-first-line-of-the-dockerfile)). The chart in `deploy/argocd/` stays as
it is, and nothing changes in Argo CD.

What I cannot promise is something I cannot see from here: whether your four repos may use
the company's build machines the way the defect agent's repos do. The
[four checks](#before-you-start-four-checks) look at that, and the first run (F3) proves it.
A run that fails changes nothing that runs. It stops before it writes a tag. At worst an
image that nobody uses is left in the registry.

The work, in order:

1. **Part E.** Store the keys in the four repos. Done, except for the date of the token.
2. **Part F.** The backend repo: add one script and one workflow, run it once with the button,
   and sync production.
3. **Part G.** The same for the frontend and the two MCP servers. One file each.
4. **Part H.** Add the button for stage, and use it once.

You can stop after any part. What is done by then keeps working, and everything else is done
by hand as before.

---

## How the pieces work together

1. A **workflow** is a text file in a repo, in the folder `.github/workflows/`. It is a list
   of steps. GitHub runs the steps. This part of GitHub is called **GitHub Actions**.
2. The steps run on a **build machine** of the company (GitHub calls it a "runner"). It is a
   machine that waits for work. It has Docker, Git and Python, and nothing of yours. Every run
   starts by downloading your code.
3. A workflow starts for a reason that is written in its file. Here there is one reason only:
   the button `Run workflow` on the repo's "Actions" page. Nothing starts by itself. The
   button asks which branch to build.
4. The workflow **Publish** does what you did by hand in Part A of the deploy guide, in the
   same order: get the code, build the image, look into it, push it. Then it does what you
   did with the pencil: it writes the new tag into the production settings file on `master`
   of the backend repo. That is a normal commit, made under the name `data-agent-ci`.
5. Nothing else changes about the deployment. Git is still the source of truth, and Argo CD
   still reads `deploy/argocd/` on `master`. GitHub Actions never talks to the cluster. It
   only changes a line in Git, as you did.
6. Production changes when you press `SYNC` on `data-agent-prod` in Argo CD, as today.
7. For stage, a second workflow, **Copy production to stage**, copies the tags from the
   production file into the stage file. It has a button too and never starts by itself.
   Then you press `SYNC` on `data-agent-stage`.
8. The keys are not in the workflow files. They are stored in the repo's settings as
   **repository secrets**, and the workflow refers to them by name.

```
You: git push of your branch to one of the four repos          (starts nothing)
You: tab "Actions", "Publish", button "Run workflow", choose the branch
   |
   v
GitHub Actions: workflow "Publish" of that repo, on a build machine of the company
   |   1. get the code of that branch       what "git pull" and "git clone" did
   |   2. build the image                   docker build
   |   3. look into the image               docker run ... cat config.yaml
   |   4. push it to the registry           docker push
   |   5. write the tag into                what the pencil did
   |      deploy/argocd/environments/production/data-agent.yaml
   |      on branch master of the backend repo
   v
You: Argo CD, data-agent-prod: REFRESH, DIFF, SYNC                       (stays by hand)
   v
https://dice.gtrai.sec.samsung.net/data-agent runs the new version.


Later, when stage should have the same version:

You: button "Run workflow" of "Copy production to stage", in the backend repo
   |   copies the tags of the production file into    what the pencil did
   |   deploy/argocd/environments/stage/data-agent.yaml
   v
You: Argo CD, data-agent-stage: REFRESH, DIFF, SYNC                      (stays by hand)
   v
https://stage.gtrai.sec.samsung.net/data-agent runs the same version.
```

---

## Words used

| Word | Meaning |
|---|---|
| GitHub Actions | The part of GitHub that runs workflows. Every repo has a tab "Actions" for it |
| Workflow | A text file in `.github/workflows/` that lists steps. This guide has two kinds: `Publish` and `Copy production to stage` |
| Run | One execution of a workflow. Each run has a page with its steps and their output |
| Step | One line of work in a run, for example "Build the image". Green tick: done. Red cross: failed, and the run stops there. Grey: left out on purpose |
| Build machine (runner) | A machine of the company that executes the steps. A workflow names the kind it wants by labels. Here: `code-linux` and `code-xlarge`, the ones the defect agent uses |
| Ready-made step (action) | A step somebody else wrote, used by name, for example `actions/checkout@v4` ("download the code") |
| Repository secret | A key or password stored in a repo's settings, under a name. A workflow can use it, nobody can read it back, and GitHub replaces it by `***` in every output. Not the same thing as the Kubernetes Secret of the deploy guide, which lives in the cluster |
| Token (personal access token) | A key that GitHub makes for your account. A program that shows it may do what the token allows, as you. Here: write a commit into the backend repo |
| `Run workflow` | The button that starts a workflow by hand. It is on the "Actions" page, after you click the workflow's name in the left list. Its box has a list of the repo's branches |
| Summary | The first page of a run. The workflows of this guide write their result there |
| `[skip ci]` | Words in a commit message. They tell GitHub to start no workflow for that commit |
| Image, tag, registry, values file, Sync | As in the deploy guide. This guide calls a values file a "settings file" as well |

---

## How the defect agent does it, and what the data agent copies

Read from two files you gave me: `defect-studio-backend-service/.github/workflows/deploy-publish.yaml`
and `argocd-application-repository/.github/workflows/deploy-production.yaml`. The first one
is the model for this guide. It works in your company today, so everything I took from it is
known to work there.

| | Defect agent | Data agent |
|---|---|---|
| Starts on | A push to `main` that changes code, or the button | The button only. Its box asks which branch to build |
| Build machines | `[code-linux, code-xlarge]` | The same |
| Ready-made steps | `actions/checkout@v4`, `code-actions/docker-setup-buildx-action@v3`, `code-actions/docker-login-action@v1`, `code-actions/docker-build-push-action@v5` | The same four, in the same versions |
| Keys for the registry | Repository secrets `DOCKER_USERNAME`, `DOCKER_PASSWORD` | The same names |
| Key for writing the tag | Repository secret `GITOPS_REPO_TOKEN` | The same name |
| Tag | The date, then the commit | The same form, as in Part A |
| Where the tag is written | `environments/stage/defect-studio.yaml` in its own repo for deployment files | `deploy/argocd/environments/production/data-agent.yaml` in the backend repo |
| Stage | Gets every build first. Argo CD syncs by itself | Gets what production has, with a second button. You press `SYNC` yourself |
| Production | A long workflow: it asks Argo CD what stage runs, builds the frontend again, makes a version number, commits, syncs through Argo CD, tests the address, and publishes releases in three repos | `Publish` writes the tag for it directly. You press `SYNC` yourself |

Six differences, each on purpose:

- **The order is the other way round.** The defect agent builds for stage and promotes to
  production. The data agent builds for production and copies to stage. You asked for that
  on 2026-12-08 (Decisions, point 5).
- **Nothing starts on a push.** The defect agent builds on every push to `main`. That fits
  a build that goes to stage. A build that goes to production should start only when a
  person asks for it (Decisions, point 6).
- **Production is simpler.** The defect agent's production workflow needs a key for Argo CD,
  a program downloaded from the company's file store, and a helper script in its repo. None
  of that exists for the data agent, and each piece is something that can break. Writing
  one line and pressing `SYNC` needs none of it.
- **The image is looked into before it is pushed**, as you did by hand in Part A. The defect
  agent's `Publish Backend` pushes without looking.
- **A switch the defect agent has is left out.** Its workflow stops at once unless a
  variable named `ENABLE_INTERNAL_MIRROR` is set in the repo, so that it does nothing in a
  copy of the repo elsewhere. The data agent's files reach the same without a setting: on
  `github.com` the job is skipped.
- **The settings files are in a code repo.** For the defect agent they are in a repo of their
  own. For the data agent the backend's workflow writes into the repo it lives in.

---

## What you do today and what you will do

For one new version of one program, from the code change to production and then to stage:

| | Today | After this guide |
|---|---|---|
| 1 | Push the code to the company repo | Push the code to the company repo, to any branch |
| 2 | Log in on `10.240.35.180`, `git pull` in the code folder | Press `Run workflow` of `Publish` and choose the branch |
| 3 | The pieces of A2, A3, A4 or A5: prepare, build, look, push | Nothing. `Publish` does them |
| 4 | Write the tag down. Put it into the production file on `master` with the pencil | Nothing. `Publish` writes it |
| 5 | Argo CD, `data-agent-prod`: `REFRESH`, `DIFF`, `SYNC` | The same. This stays by hand |
| 6 | Test on production | Test on production |
| 7 | For stage: put the same tag into the stage file on `master` with the pencil | Press `Run workflow` of `Copy production to stage` |
| 8 | Argo CD, `data-agent-stage`: `REFRESH`, `DIFF`, `SYNC` | The same. This stays by hand |

Steps 3 and 4 run without you. I cannot say how long they take before the first run. The
build is the long part, and the build machines are not the server.

What does not change: the chart, the two settings files and their place, the two Argo CD
Applications and the way they are synced, the Kubernetes Secrets, the doors, the databases.
A changed setting is still a line you change on `master` with the pencil.

---

## All names in one place

| Thing | Value |
|---|---|
| The four repos | The backend repo `GT8-AutomationVision/cosmo-data-agent-backend`, and the repos of the frontend, the MongoDB MCP server and the Milvus MCP server on the company GitHub |
| Workflow `Publish` | One in each of the four repos, as the file `.github/workflows/publish.yaml` |
| Workflow `Copy production to stage` | Only in the backend repo, as the file `.github/workflows/copy-to-stage.yaml` |
| The script that writes tags | `deploy/ci/set_image_tag.py`, on branch `master` of the backend repo. All five workflows use that one copy |
| Repository secrets, in each of the four repos | `DOCKER_USERNAME`, `DOCKER_PASSWORD`, `GITOPS_REPO_TOKEN` |
| Build machines | The labels `code-linux` and `code-xlarge` |
| File that `Publish` changes | `deploy/argocd/environments/production/data-agent.yaml`, and in it one `tag:` line |
| File that `Copy production to stage` changes | `deploy/argocd/environments/stage/data-agent.yaml`, and in it up to four `tag:` lines |
| Who makes these commits | The name `data-agent-ci`. It is only a name on the commit. The commit is pushed with your token |
| Their messages | `[deploy] production backend image 2026.12.08-1a2b3c4 from branch master [skip ci]` and `[deploy] stage gets the production version of: all [skip ci]` |
| Tag of an image | The date in Korea, a hyphen, the first seven characters of the commit: `2026.12.08-1a2b3c4` |
| Registry and image names | Unchanged: `dice-docker-local.bart.sec.samsung.net/` with `cosmo-data-agent-backend`, `cosmo-data-agent-frontend`, `cosmo-mongodb-mcp-server`, `cosmo-milvus-mcp-server` |
| Argo CD Applications | Unchanged: `data-agent-stage` and `data-agent-prod` |

Which block of the settings files belongs to which repo:

| Repo | Block | Line inside the image's `config.yaml` |
|---|---|---|
| Backend | `backend:` | `server_port: 18080` |
| Frontend | `frontend:` | None. The frontend image has no `config.yaml` |
| MongoDB MCP server | `mongodbMcp:` | `server_port: 10420` |
| Milvus MCP server | `milvusMcp:` | `server_port: 10422` |

Where the six files are on this PC, and where each one goes:

| File in this repo | Goes into | As |
|---|---|---|
| `deploy/ci/set_image_tag.py` | Backend repo | `deploy/ci/set_image_tag.py`, the same path |
| `deploy/github-actions/backend/publish.yaml` | Backend repo | `.github/workflows/publish.yaml` |
| `deploy/github-actions/backend/copy-to-stage.yaml` | Backend repo | `.github/workflows/copy-to-stage.yaml` |
| `deploy/github-actions/frontend/publish.yaml` | Frontend repo | `.github/workflows/publish.yaml` |
| `deploy/github-actions/mongodb-mcp/publish.yaml` | Repo of the MongoDB MCP server | `.github/workflows/publish.yaml` |
| `deploy/github-actions/milvus-mcp/publish.yaml` | Repo of the Milvus MCP server | `.github/workflows/publish.yaml` |

The folder `deploy/github-actions/` is only a place to keep the text, like
`deploy/argocd/applications/`. GitHub does not read it. GitHub reads `.github/workflows/`
and nothing else. If a file there and its copy here ever differ, the one in
`.github/workflows/` of the company repo is the one that runs.

---

## Decisions I made, and why

One way again, not a list of options. Point 5 is yours: you asked for it on 2026-12-08.
Points 6, 9 and 10 follow from it.

1. **One workflow per repo, with the same name and the same steps.** `Publish` in each of the
   four repos. The three Python ones differ only in a few lines with names. One press in one
   repo builds that one image and changes that one tag. The other three programs are not
   touched and not restarted.

2. **The image is built exactly as in Part A.** The `Dockerfile` of each repo is used as it
   is in the repo. One line of it had to change on 2026-12-09, the first, which names the
   base image ([F2a](#f2a-change-the-first-line-of-the-dockerfile)). The three Python images
   get the same build folder as on the server: the code
   in a folder of its own, a `config.yaml` of one line beside it, and the same list of things
   that stay out. The tag has the same form. An image built by GitHub and one built by hand
   from the same commit are made from the same code, by the same `Dockerfile`, with the same
   things left out.

   One thing follows from that. The build machine only has what is committed in the company
   repo. A file that lies in a folder on the server and was never committed is missing there.
   Check 12 looks for such files.

3. **The image is looked into before it is pushed.** For the Python images: the `config.yaml`
   inside must be the one line, and the folder `tests` must be absent, which shows that the
   list of things to keep out was used. For the frontend: `server.js` must be there and
   `.env` must not. If a look fails, the run stops and nothing is pushed. The content of a
   `config.yaml` is never printed, in case it is the wrong one.

4. **A tag that is in the registry is not built again.** The deploy guide has the rule that a
   tag is never reused for other content. If the same commit was built on the same day
   already, `Publish` skips the build and only writes the tag. That is what happens when you
   press `Re-run jobs` on a run, or the button twice for the same branch. One exception:
   branch `master` of the backend repo. Each run ends with a commit to that branch, so the
   next run there sees a new commit and builds again. That costs a few minutes and harms
   nothing.

5. **Production first.** `Publish` writes into the production file and never touches the
   stage file. Stage gets a version only as a copy of what the production file has
   (point 10). So a version is not tried on stage before production gets it. Three things
   stand in for that test: the look into the image (point 3), the `DIFF` you see before you
   press `SYNC` (point 9), and the short way back ([Going back](#going-back)). For a change
   you do not trust there is still a way to let stage run it first:
   [The new version on stage before production](#the-new-version-on-stage-before-production).

6. **Nothing starts by itself.** `Publish` has one trigger, its button. In the first version
   of this guide it also started on every push to `master`. With production first that would
   put a new production version into Git with every push, and the next `SYNC` on
   `data-agent-prod`, pressed for any reason, would take it along. Now a version reaches the
   production file only when a person pressed the button for it.

   The commits of `data-agent-ci` end with `[skip ci]` all the same. No workflow starts on a
   push today, so the words do nothing. They are there for the day one does.

7. **One small script writes the tags, and all five workflows use it.** It is
   `deploy/ci/set_image_tag.py`, on `master` of the backend repo. It changes the `tag:` line
   of one block and leaves every other line and every comment as it is. The defect agent
   keeps such a script inside each workflow file. With five workflows that would be five
   copies to keep equal.

8. **The button builds the branch you choose.** The box of `Run workflow` has a list of the
   repo's branches, with `master` preselected. `Publish` builds the one you choose. The
   run's summary and the commit message name the branch, so the history of the production
   file says what production got and where it came from.
   [What to know about branches](#what-to-know-about-branches) has the rest.

9. **Both Syncs stay with a person.** The buttons in GitHub change Git only. Between a button
   and its `SYNC` you see in `DIFF` exactly what will change, and nothing happens until you
   press `SYNC`. A new backend interrupts running answers for about a minute (deploy guide,
   Decisions, point 8), so the moment should be yours to choose. The first version of this
   guide let stage sync by itself. That is gone: stage now changes only after you pressed
   its button, and one `SYNC` behind it is no burden.

10. **The stage button copies from production. It does not take a tag you type.** What goes
    to stage is what the production file says. It refuses to move stage to an older version:
    if the date in a production tag is earlier than the date in the stage tag, it stops and
    changes nothing. A tick box overrides that for the case that you go back on purpose.

    It copies from the file, not from the cluster. If `Publish` ran and you have not pressed
    `SYNC` on `data-agent-prod` since, the file is ahead of what production runs, and stage
    gets that newer version.

11. **The keys.** Three repository secrets with the names the defect agent uses. The one that
    writes the tag is a personal access token of your account, as you may have made one for
    Argo CD in B3. It is the simplest thing that works, and it has two weak points, both in
    [What is still open](#what-is-still-open-after-this): it ends on a date, and it can do
    more than this job needs.

12. **The workflows run no tests.** They build what is on the branch you choose. Running
    `pytest` first would be a good next step, but one test of the backend fails today for a
    reason that has nothing to do with deploying, and it would block every build.

13. **Nothing is taken away.** Building by hand as in Part A still works, and so does the
    pencil. A tag is a tag, whoever wrote it.

---

## Before you start: four checks

Each takes a few minutes. They are about permissions and about what is committed, which are
the two things I cannot see from here.

**Results:** Checks 9 to 11 reported on 2026-12-08. Check 10 answered by the first run of F3
on 2026-12-09.

| Check | Result |
|---|---|
| 9. The four repos | 2026-12-08: all four have the tabs "Actions" and "Settings". The branch is `master` in all four |
| 10. The build machines | 2026-12-09: yes, for the backend repo. The first run of F3 was taken at once by the build machine `code-runner-108-157-xlarge-2` of the group `code-linux`, and it downloaded all four ready-made steps. The other three repos show it at their own first run (Part G) |
| 11. The registry keys | 2026-12-08: no organization secrets in any of the four repos. You stored `DOCKER_USERNAME`, `DOCKER_PASSWORD` and `GITOPS_REPO_TOKEN` as repository secrets in all four. Part E is done, except for the date of the token: see below |
| 12. Is everything committed? | Not reported yet |

**The token ends on 2026-12-08, as you wrote its date.** If that is right, the step "Write the
tag into the production settings" turns red from the next day on, in every run. Before F3,
make a token with a later date (E2) and put it into the four repos in place of the old one
([The token ran out](#the-token-ran-out), steps 1 and 2).

### Check 9. Do the four repos have Actions, and may you change their settings?

Open each of the four repos on the company GitHub and fill in this table:

| Repo | Is there a tab "Actions"? | Is there a tab "Settings"? | Name of the branch shown at the top left of the file list |
|---|---|---|---|
| Backend | | | `master` |
| Frontend | | | |
| MongoDB MCP server | | | |
| Milvus MCP server | | | |

- **No tab "Actions":** Actions is switched off for that repo. If you have "Settings": open
  it, then "Actions", "General", and choose "Allow all actions and reusable workflows". If
  that choice is greyed out, the organization decides it, and the person who looks after
  `GT8-AutomationVision` has to allow it.
- **No tab "Settings":** you can change the code but not the settings, so you cannot store
  keys (Part E). Somebody who has the tab has to do Part E for that repo, or make you an
  admin of it.
- **The branch name:** it is the branch a new workflow file is put on (Part G), and the one
  that is preselected in the box of `Run workflow`.

### Check 10. May these repos use the company's build machines?

This is the check that matters most, and it has no page that answers it for certain. Two
looks help:

1. In the backend repo: "Settings", "Actions", "Runners". If machines are listed there and
   their labels include `code-linux` and `code-xlarge`, the answer is yes.
2. If the list is empty, that proves nothing, because machines that belong to the whole
   organization are often not shown on this page. Open the same page in a repo of the defect
   agent, for example `defect-studio-backend-service`. If it looks the same there, the data
   agent repos are probably in the same position as the defect agent's.

The proof is the first run, in F3. A run whose only job stays yellow with the words "Waiting
for a runner to pick up this job" for more than ten minutes means: no. Then somebody who
looks after the organization's build machines has to allow them for the four repos. To tell
that person which machines you mean, open any finished run of `Publish Backend` in the
defect agent's repo, click its job, and open the first line, "Set up job". It names the
machine and its group.

### Check 11. Are the registry keys there already?

An organization can give a key to all of its repos at once. If yours did, half of Part E is
done.

In the backend repo: "Settings", then "Secrets and variables", then "Actions". On an older
GitHub the menu is called "Secrets".

Look for a list named "Organization secrets" on that page.

- `DOCKER_USERNAME` and `DOCKER_PASSWORD` are both listed: skip E1 for every repo that shows
  them. Look at this page in each of the four repos, because an organization can share a key
  with some repos only.
- They are not listed, or there is no such list: do E1.

A `GITOPS_REPO_TOKEN` in that list is the defect agent's. It was made for the defect agent's
repo, and I do not know whether it may write into yours. Make your own in E2. A repository
secret with the same name wins over the organization's.

### Check 12. Is everything the builds need committed?

One paste on the server `10.240.35.180`. It only reads. It is one long line:

```bash
for d in data-agent-backend/cosmo-data-agent-backend mongodb-mcp-server/cosmo-mongodb-mcp-server milvus-mcp-server/cosmo-milvus-mcp-server data-agent-frontend/cosmo-data-agent-frontend; do echo "== $d"; git -C /home/cosmo/projects/$d status --short --branch; echo "in Git: $(git -C /home/cosmo/projects/$d ls-files Dockerfile .dockerignore | tr '\n' ' ')"; done
```

For each of the four code folders it prints the branch, the files that differ from what is
committed, and whether the `Dockerfile` is part of the repo.

**You should see**, four times, something like:

```
== data-agent-backend/cosmo-data-agent-backend
## master...origin/master
 M config.yaml
in Git: Dockerfile
```

How to read it:

| What you see | Meaning | What to do |
|---|---|---|
| `## master...origin/master` and nothing behind it | The folder is on branch `master` and has what the company repo had at your last `git pull` | Nothing. The name before the dots is the branch for Check 9 |
| The same line ends with `[ahead 2]` | Two commits exist on the server only. The build machine will not have them | Push them to the company repo |
| The same line ends with `[behind 3]` | The company repo is newer than this folder | Nothing |
| ` M config.yaml`, in a Python folder | The settings file of the server | Nothing. It never goes into an image |
| Another line with ` M` or `??`, in a Python folder | A changed or new file that is not committed. The images you built by hand did not have it either, because A2 to A4 copied committed code only | Nothing, unless it is code the program needs. Then commit and push it |
| A line with ` M` or `??`, in the frontend folder | **Look at these.** A5 built from the folder as it was, so the image that runs today contains these files. The build machine will not have them | If the program needs the file, for example a picture under `src/`: commit and push it. Otherwise nothing |
| `in Git: Dockerfile`, and for the frontend `in Git: .dockerignore Dockerfile` | The files are in the repo | Nothing |
| `in Git:` with nothing behind it, in a Python folder | The `Dockerfile` lies beside the code folder only, where A2 to A4 took it from | Put it into the repo: on the repo's web page, "Add file", "Create new file", name `Dockerfile`, and as content what `cat /home/cosmo/projects/data-agent-backend/Dockerfile` prints (for the other two, the folder of that program). Commit to the branch of Check 9 |
| Frontend: `in Git: Dockerfile` without `.dockerignore` | The frontend repo has no list of things to keep out of its image | Add a file `.dockerignore` to the frontend repo with these seven lines: `.git`, `node_modules`, `.next`, `.env`, `.env.*`, `!.env.example`, `dev` |
| `detected dubious ownership` | The folder belongs to another Linux user | Run the one `git config` line that the message itself prints, then paste again |

---

## Part E: the keys

`Publish` needs three keys, and `Copy production to stage` needs the third of them. They are
stored as repository secrets, in each of the four repos, under the same three names.

| Name | What it is | Who uses it |
|---|---|---|
| `DOCKER_USERNAME` | The user name for the registry | `Publish`, to push the image |
| `DOCKER_PASSWORD` | The key for the registry | `Publish`, to push the image |
| `GITOPS_REPO_TOKEN` | A token that may write into the backend repo | `Publish` and `Copy production to stage`, to change a tag in Git |

**How to store a repository secret.** In the repo: "Settings", "Secrets and variables",
"Actions", the button "New repository secret". Type the name exactly as in the table, paste
the value into the box "Secret", press "Add secret".

Three things to know:

- GitHub never shows the value again. You can only replace it ("Update") or delete it.
- A name written differently, for example in small letters, is another secret. The workflow
  then says that the key is missing.
- Take care that no space or line break comes along at the end when you paste.

### E1. The registry keys

Skip this for every repo where Check 11 found both names under "Organization secrets".

In each of the four repos, store two secrets:

| Name | Value |
|---|---|
| `DOCKER_USERNAME` | The user name you used for `docker login` in Check 1 of the deploy guide |
| `DOCKER_PASSWORD` | The key you used as the password there. Not your Knox password |

That account has pushed all four images before (2026-12-02), so it may write to the registry.

**You should see:** both names in the list "Repository secrets", in all four repos.

### E2. Make the token that writes the tags

1. On the company GitHub, click your picture at the top right, "Settings", "Developer
   settings", "Personal access tokens". If there are two kinds, take "Tokens (classic)".
   Press "Generate new token".
2. Fill in:

   | Field | Value |
   |---|---|
   | Note | `data-agent-ci` |
   | Expiration | The longest your company allows |
   | Scopes | Tick `repo`. Nothing else |

3. Press "Generate token" and copy it. GitHub shows it only once.

Write the date on which it ends into your calendar. On that day every `Publish` and the
stage button stop working until you make a new one
([The token ran out](#the-token-ran-out)).

The token is a key to every repo you can change. Do not put it into a file, a chat or a
message to me. It belongs in the next step and nowhere else.

### E3. Store the token in the four repos

In each of the four repos, store one more secret, as described at the start of Part E:

| Name | Value |
|---|---|
| `GITOPS_REPO_TOKEN` | The token from E2 |

**You should see:** in each of the four repos, the three names `DOCKER_USERNAME`,
`DOCKER_PASSWORD` and `GITOPS_REPO_TOKEN`. The first two may be under "Organization secrets"
instead.

Nothing runs yet. A secret does nothing until a workflow asks for it.

---

## Part F: the backend repo

Three files go into the backend repo. Two in this part, the third in Part H.

**How to add a file on the company GitHub without Git commands.** On the repo's web page,
with branch `master` selected: "Add file", "Create new file". Type the whole path into the
name box, with the slashes. Each slash makes a folder. Paste the content, press "Commit
changes", and commit directly to `master`.

**Paste the text exactly as it is.** In these files the spaces at the start of a line carry
meaning. Copy a file from the [appendix](#appendix-every-file) with the copy button of its
grey box, or from the file on this PC, and do not let an editor change the indentation.

### F1. Add the script

| | |
|---|---|
| Repo | Backend, branch `master` |
| Path to type | `deploy/ci/set_image_tag.py` |
| Content | [`deploy/ci/set_image_tag.py`](#deployciset_image_tagpy) |

**You should see:** the file on the repo's web page under `deploy/ci/`. Nothing starts.

### F2. Add the workflow `Publish`

| | |
|---|---|
| Repo | Backend, branch `master` |
| Path to type | `.github/workflows/publish.yaml` |
| Content | [`deploy/github-actions/backend/publish.yaml`](#deploygithub-actionsbackendpublishyaml) |

The name starts with a dot: `.github`.

**You should see:** on the tab "Actions", a workflow named `Publish` in the list on the left.
No run has started. This workflow never starts by itself.

If the page shows a red message about the file instead, a line lost its indentation while
pasting. Open the file with the pencil and compare it with the appendix.

### F2a. Change the first line of the `Dockerfile`

Added 2026-12-09, after the first try of F3.

**The first try, on 2026-12-09.** You pressed `Run workflow` for a working branch, not for
`master`. You wrote its name as `feat/auth-admin-satge`. This is what the run showed, step
by step:

| Step | What the run showed |
|---|---|
| Set up job | Taken at once by the build machine `code-runner-108-157-xlarge-2` of the group `code-linux`. All four ready-made steps were downloaded. This answers Check 10: yes |
| Check the keys | Green. The three secrets are there |
| Get the code | Green. The newest commit of the branch, `b00ab39` |
| Name the image | `dice-docker-local.bart.sec.samsung.net/cosmo-data-agent-backend:2026.12.09-b00ab39` |
| Set up the builder | Green |
| Log in to the registry | `Login Succeeded!` The two registry keys are right |
| Look whether the registry has this tag already | "is not in the registry yet. It is built now." |
| Prepare the build folder | Green. So the `Dockerfile` is in the repo |
| Build the image | **Red**, at the first line of the `Dockerfile` |
| Every step behind it | Did not run. Nothing was pushed and nothing was written to Git. Production and stage are exactly as they were |

So your setup works: the build machine, the keys, the login. The only thing that failed is
the download of one image.

The yellow lines in the log are not errors. `The punycode module is deprecated` and
`The save-state command is deprecated` are notes about the ready-made steps.

The red lines:

```
#2 [internal] load metadata for docker-remote.bart.sec.samsung.net/python:3.13.13
#2 ERROR: ... 403 Forbidden
denied: Artifact download request rejected: library/python/sha256__37c6.../manifest.json
was not downloaded due to the download blocking policy configured in Xray for docker-remote-cache.
```

**What it means.** The first line of a `Dockerfile` names the **base image**: a ready-made
image with Linux and Python, on top of which yours is built. Yours was `python:3.13.13`,
fetched through the company registry. That registry has a security scanner, named **Xray**.
It examines every image that comes from outside, and a rule of the company makes the registry
refuse an image that the scanner found unsafe, or has not finished examining. The message
does not say which of the two it was. Nothing is wrong with your code, your keys or the
workflow.

**Why the server could build with the same line.** Most likely because Docker on
`10.240.35.180` still has its own copy of `python:3.13.13` from an earlier download. Docker
uses a copy it has and does not ask the registry for it again. A build machine starts empty
every time, so it has to ask. I conclude this from how Docker works. I cannot look at the
server.

**The way out** is a base image the scanner lets through, not a way around the scanner.

| | Before | Now |
|---|---|---|
| First line | `FROM docker-remote.bart.sec.samsung.net/python:3.13.13` | `FROM docker-remote.bart.sec.samsung.net/python:3.13-slim` |
| What it is | The full variant: about 1 GB, with several hundred Linux packages (compilers, picture libraries, Git) that the data agent never uses | The small variant (`slim`): Linux with only what Python itself needs |
| How fresh | A name with all three numbers is no longer renewed once a newer Python 3.13 is out. Its Linux packages grow old, and a scanner finds more known holes in them every month | Renewed all the time, always with the newest Python 3.13 |

Few packages and new packages are what a scanner lets through. The other programs of the
cluster use the same kind of image: DICE `python:3.11-slim`, the defect agent
`python:3.12-slim`.

**What I cannot promise:** that the registry hands out `python:3.13-slim`. I cannot ask it
from here. The next run is the test, and a failed run changes nothing.

**What changes inside your image.** Python stays 3.13, with a newer last number. The Linux
tools of the full variant are gone. I checked on this PC that the three Python programs do
not need them: every package of each `requirements_py313_prod.txt`, with everything it pulls
in, exists ready-made for Linux and Python 3.13, so nothing has to be compiled during the
build. And the code of the three programs starts no other program. What I could not do is
run the image, because this PC has no Docker. So let stage run this first image before
production does (F5).

**What to do.** The build takes the `Dockerfile` from the branch you choose in the box of
`Run workflow`, not from `master`. So the line has to change on the branch you build. The
first try built `feat/auth-admin-satge`, so the line changes there, and on `master` as well.

1. The backend repo on the company GitHub. In the branch list at the top left of the file
   list, choose `feat/auth-admin-satge`.
2. Click the file `Dockerfile` in the top folder, then the pencil.
3. Change the first line, and only that line:

   ```
   FROM docker-remote.bart.sec.samsung.net/python:3.13-slim
   ```

4. Press "Commit changes" and commit directly to that branch.
5. Do steps 1 to 4 once more with `master` chosen in the branch list.
6. Tab "Actions", `Publish`, `Run workflow`. In the box, choose `feat/auth-admin-satge` and
   press the green `Run workflow`. This is F3.

**You should see** after step 5: the file with the new first line on both branches, and no
run has started. After step 6: a new run, whose step "Build the image" goes past the first
line and downloads the Python packages.

Do not press `Re-run jobs` on the red run. That builds the same commit as before, with the
old line.

The change on `master` is for every branch that is made from it later. The same line on both
sides does no harm when the branch is merged into `master` one day: Git sees that both say
the same.

**Before step 6: the token.** You wrote that `GITOPS_REPO_TOKEN` ends on 2026-12-08. The
first try stopped before the step that uses it, so the run did not show whether it still
works. If you have not made a new one, do that first
([The token ran out](#the-token-ran-out), steps 1 and 2). Otherwise the last step, "Write the
tag into the production settings", turns red. The image is in the registry by then, and only
the tag is not written.

**What this run writes.** `Publish` writes the tag of the branch you build into the
**production** settings file, whatever the branch is called. Nothing goes live before you
press `SYNC` on `data-agent-prod`. If this branch is meant for stage only, follow
[A branch that should run on stage only](#a-branch-that-should-run-on-stage-only) and do not
sync production.

**If the new run is red again:**

| What you see | What it means | What to do |
|---|---|---|
| The same Xray message, now for `python:3.13-slim` | A freshly renewed image may be refused until the scanner has finished with it | Wait ten minutes and press `Re-run jobs` once. Here that is right, because no file changes. Still red: send me the lines |
| The same Xray message, still for `python:3.13.13` | The run built a branch that has the old line | Look at the first line of the `Dockerfile` on the branch you chose in the box |
| "Build the image" is red at a line with `pip` | The build has never come this far on a build machine. Whether `pip` reaches the store of Python packages from there is not proven | Send me the lines ([If something goes wrong](#if-something-goes-wrong)) |
| Another step is red | | Click it and send me its last lines |

Three things to know:

- **Each branch has its own `Dockerfile`.** Any other branch that was made before this
  change still has the old line, and a build of it is refused in the same way. Change the
  line on it with the pencil as above, or merge `master` into it
  ([What to know about branches](#what-to-know-about-branches)).
- **The two MCP servers have the same first line.** Change it in their repos in the same way
  before their first run (G2, G3).
- **Part A on the server is not touched.** A2 to A4 take the `Dockerfile` that lies beside
  the code folder there. It keeps the old line, and it keeps working as long as Docker on
  the server keeps its copy of the old image.

**What I changed on this PC on 2026-12-09.** The same first line in the `Dockerfile` of this
repo, the row "Base image" in `docs/architecture.en.md` and `docs/architecture.kr.md`, and
this guide. Nothing is committed. The workflow files did not change, so there is nothing to
paste into `.github/workflows/` again.

### F3. The first run, with the button

This run ends with a new tag in the production settings file. Production itself does not
change before you press `SYNC` in F5.

1. Tab "Actions". Click `Publish` in the list on the left.
2. On the right, press `Run workflow`. A small box opens. It has one field, "Use workflow
   from", with a list of the repo's branches. Choose the branch you want to build and press
   the green `Run workflow` in the box. `master` is preselected. Any other branch works too
   if it has the workflow file and the new first line in its `Dockerfile` (F2a).
3. After a few seconds a new line appears in the list, with a yellow circle. Click it, then
   click the box `publish`.

The job first waits for a build machine. That should take seconds. If it takes more than
ten minutes, see Check 10.

**You should see** the steps turn green one after the other:

| Step | What it does | If it turns red |
|---|---|---|
| Set up job | GitHub's own first line, once a build machine has taken the job | |
| Check the keys | Looks whether the three secrets exist | It names the missing one. Part E |
| Get the code | Downloads the newest commit of the branch you chose | |
| Name the image | Makes the tag and prints it | |
| Set up the builder | Starts the build program | |
| Log in to the registry | `docker login` with the two registry keys | The keys are wrong. E1 |
| Look whether the registry has this tag already | Decides whether to build | |
| Prepare the build folder | Writes the one-line `config.yaml` and the list of things to keep out | No `Dockerfile` in the repo. Check 12 |
| Build the image | `docker build`. The longest step | See [If something goes wrong](#if-something-goes-wrong) |
| Look into the image | Reads the `config.yaml` inside and looks for the folder `tests` | The message says which of the two |
| Push the image | `docker push` | The account may not write. E1 |
| Write the tag into the production settings | Changes the `tag:` line under `backend:` in the production file and commits it to `master` | `GITOPS_REPO_TOKEN`. E2, E3 |
| Tidy up the build machine | Removes the image and the working copy from the build machine | |

At the end the circle of the run is green. Click "Summary" at the top left of the run. Under
the heading "Production settings file" it shows the branch, the image and one line such as:

```
backend     2026.12.07-f95e755 -> 2026.12.08-1a2b3c4
```

On the left is what production has, on the right the new tag. Below it the summary says that
nothing has changed in the cluster yet.

Two things that are normal:

- **The four steps from "Prepare the build folder" to "Push the image" are grey**, and the
  step before them says the tag "is in the registry already". This commit was built on the
  same day before. The run then only writes the tag.
- **A yellow note at the top of the run**, for example one about "Node.js". Such notes are
  about the ready-made steps. They are not errors.

If a step is red, click it. Its last lines say why. Nothing was written to Git unless the
step "Write the tag into the production settings" is green, so a failed run leaves
production and stage exactly as they were.

How to start again depends on what the fix was:

- **The fix was outside the code**, for example a key in "Settings", or waiting: press
  `Re-run jobs` at the top right of the run (on some versions `Re-run all jobs`). It builds
  the same commit again.
- **The fix was a change of a file in the repo**, for example the `Dockerfile` or the
  workflow file: start a new run with `Run workflow`, as in step 1. `Re-run jobs` would
  build the old commit, without your fix.

### F4. Look at what the run did

1. The backend repo, tab "Code", then the link with the number of commits. The newest commit
   on `master` is `[deploy] production backend image <tag> from branch <branch> [skip ci]`,
   with the branch you built. The commit is on `master` also when you built another branch,
   because the settings files are there.
2. Open `deploy/argocd/environments/production/data-agent.yaml`. Under `backend:` the line
   `tag:` has the new tag. The button "History" on the file's page lists the commit, and a
   click on it shows that one line changed and nothing else.
3. Tab "Actions". There is no second run of `Publish`.

**You should see** all three. If a second run did start, tell me before you go on.

### F5. Sync production and test it

This is the first image that was not built on the server, and production is the first place
that runs it. Two things before you press `SYNC`:

- **Write down the tag that production has now.** It is the left one in the summary line of
  F3, for example `2026.12.07-f95e755`. It is the tag you put back if something is wrong.
- **Let stage run this first image before production does.** Since F2a it stands on another
  base image, and I could not run it here. And production's backend is replaced by stopping
  the old pod first, so an image that does not start means no backend until the old tag is
  back. Do H1 now, then follow
  [The new version on stage before production](#the-new-version-on-stage-before-production),
  and come back. On stage, look that the backend pod is `Running` and stays so, log in, and
  ask one question that needs MongoDB and one that needs Milvus.

Argo CD, `data-agent-prod`: `REFRESH`. The tile turns `OutOfSync`. Press `DIFF`.

**You should see** the image line of the Deployment `data-agent-backend` with the old and
the new tag, and nothing else. If `DIFF` shows more, something else changed on `master`
since the last production Sync. Read it before you go on.

Choose the moment: the backend is replaced, and answers that are being written are cut for
about a minute. Then `SYNC`, `SYNCHRONIZE`.

**You should see:** the backend pod is replaced, and after a minute or two the tile is
`Synced` and `Healthy`. Open `https://dice.gtrai.sec.samsung.net/data-agent`, log in, and ask
one question that needs MongoDB and one that needs Milvus (deploy guide, D9).

If something is wrong, go back first and look for the cause afterwards:
[Going back](#going-back).

---

## Part G: the other three repos

One file per repo. It goes onto `master`, the branch all three have (Check 9). The path to
type is the same in all three: `.github/workflows/publish.yaml`.

Do one repo at a time: add the file, run it, sync production, test. Then the next repo. If
something is wrong after a Sync, you then know which image it was.

**The two MCP servers need the new first line in their `Dockerfile` before their first run**
([F2a](#f2a-change-the-first-line-of-the-dockerfile)). Their line is the one the backend had,
and the registry would refuse it in the same way. The frontend's `Dockerfile` starts from
another image, `node:22-alpine`. Whether the registry hands that one out, its first run will
show.

### G1. Frontend

| | |
|---|---|
| Repo | Frontend |
| Path to type | `.github/workflows/publish.yaml` |
| Content | [`deploy/github-actions/frontend/publish.yaml`](#deploygithub-actionsfrontendpublishyaml) |

Then start it as in F3: "Actions", `Publish`, `Run workflow`.

**You should see:** the run turns green. It has no step "Prepare the build folder", because
the frontend builds straight from its own folder. Its step "Look into the image" says
`server.js is in the image, and .env is not.` The summary shows a line that starts with
`frontend`.

In the **backend** repo there is a new commit on `master`:
`[deploy] production frontend image <tag> from branch master [skip ci]`. The frontend's tag
is written into the backend repo because that is where the settings files are.

Then sync and test as in F5: `data-agent-prod`, `REFRESH`, `DIFF`, `SYNC`. `DIFF` shows one
image line, the frontend's. After the Sync, open the page and log in.

### G2. MongoDB MCP server

| | |
|---|---|
| Repo | MongoDB MCP server |
| Path to type | `.github/workflows/publish.yaml` |
| Content | [`deploy/github-actions/mongodb-mcp/publish.yaml`](#deploygithub-actionsmongodb-mcppublishyaml) |
| Before the first run | In this repo's `Dockerfile`, change the first line to `FROM docker-remote.bart.sec.samsung.net/python:3.13-slim` (F2a) |

Start it as in F3.

**You should see:** a green run, and in the backend repo the commit
`[deploy] production mongodbMcp image <tag> from branch master [skip ci]`.

Then sync as in F5, and ask one question that needs MongoDB.

### G3. Milvus MCP server

| | |
|---|---|
| Repo | Milvus MCP server |
| Path to type | `.github/workflows/publish.yaml` |
| Content | [`deploy/github-actions/milvus-mcp/publish.yaml`](#deploygithub-actionsmilvus-mcppublishyaml) |
| Before the first run | In this repo's `Dockerfile`, change the first line to `FROM docker-remote.bart.sec.samsung.net/python:3.13-slim` (F2a) |

Start it as in F3.

**You should see:** a green run, and in the backend repo the commit
`[deploy] production milvusMcp image <tag> from branch master [skip ci]`.

Then sync as in F5, and ask one question that needs Milvus.

The code of the two MCP servers may not have changed since 2026-12-02. The run builds them
anyway, because the date in the tag is new. That is wanted here: afterwards all four images
in production come from the build machines, and you know that each of the four buttons
works before the day you need it.

---

## Part H: stage with one button

Stage still has the four tags of 2026-12-02. This part gives it what production has.

### H1. Add the workflow `Copy production to stage`

| | |
|---|---|
| Repo | Backend, branch `master` |
| Path to type | `.github/workflows/copy-to-stage.yaml` |
| Content | [`deploy/github-actions/backend/copy-to-stage.yaml`](#deploygithub-actionsbackendcopy-to-stageyaml) |

**You should see:** on the tab "Actions" of the backend repo, a second workflow in the list
on the left, `Copy production to stage`. It never starts by itself.

### H2. Press the button

1. Backend repo, tab "Actions", `Copy production to stage`, `Run workflow`.
2. The box has three fields:

   | Field | Value |
   |---|---|
   | Use workflow from | Leave it on `master` |
   | Which programs get the version that production has | `all` |
   | Allow going back to an older version | Leave it empty |

3. Press the green `Run workflow`, wait for the green circle, and open the run's "Summary".

**You should see**, under "Stage settings file", four lines such as:

```
backend     2026.12.02-381ad3b -> 2026.12.08-1a2b3c4
frontend    2026.12.02-2fa7b86 -> 2026.12.08-5d6e7f8
mongodbMcp  2026.12.02-eb4632d -> 2026.12.08-9a8b7c6
milvusMcp   2026.12.02-6e0f676 -> 2026.12.08-0f1e2d3
```

On the left is what stage had, on the right what the production file says. On `master` there
is a new commit, `[deploy] stage gets the production version of: all [skip ci]`.

Nothing has changed in the cluster. The workflow changed one file in Git and ended.

The button copies what the production **file** says. If `Publish` ran and you have not
pressed `SYNC` on `data-agent-prod` since, the file is ahead of what production runs, and
stage gets that newer version.

If the run is red and the summary says "Nothing was changed", read the lines below it. The
usual reason: a production tag is older than the stage tag, because a newer one was put on
stage by hand.

### H3. Sync stage

Argo CD, `data-agent-stage`: `REFRESH`, then `DIFF`.

**You should see** four image lines.

**This first time `DIFF` may show more than that.** It shows everything that changed on
`master` since stage was synced the last time. If that was before 2026-12-03, it includes
the `nodeSelector` lines you added for `gpu08`. This Sync then also moves all nine stage pods
to `gpu08`, next to the nine of production. The two Milvus pods together ask for 24 GiB of
memory there. I said this on 2026-12-03 as well. If you do not want it now, stop here and
tell me.

Press `SYNC`, then `SYNCHRONIZE`.

**You should see:** the pods are replaced, and after a few minutes the tile is `Synced` and
`Healthy`. Open `https://stage.gtrai.sec.samsung.net/data-agent`, log in, and ask one
question.

---

## Later: everyday use

### A new version

1. Push the code to the company repo of that program. Any branch.
2. In that repo: tab "Actions", click `Publish` in the list on the left, press
   `Run workflow`.
3. In the box, open the list under "Use workflow from" and choose the branch. `master` is
   preselected.
4. Press the green `Run workflow` and wait for the green circle.
5. Argo CD, `data-agent-prod`: `REFRESH`, `DIFF`, `SYNC`.
6. Test on production.

One press deploys one program. If a change needs two repos, for example the backend and the
frontend, press the button in both, wait for both green circles, and press `SYNC` once.

For stage, whenever it should have what production has: backend repo, "Actions",
`Copy production to stage`, `Run workflow`, then `SYNC` on `data-agent-stage`. Choosing `all`
in its box is always safe: a program whose tag is the same in both files is reported as
`unchanged` and its pod is not touched.

### Which repo has which button

Each program is deployed from its own repo. The button `Publish` builds the code of the repo
it is in, and no other.

| You want to deploy | Go to | Button |
|---|---|---|
| The backend | The backend repo, `GT8-AutomationVision/cosmo-data-agent-backend` | `Publish` |
| The frontend | The frontend repo | `Publish` |
| The MongoDB MCP server | The repo of the MongoDB MCP server | `Publish` |
| The Milvus MCP server | The repo of the Milvus MCP server | `Publish` |
| Stage: give it what production has, for one program or for all four | The backend repo | `Copy production to stage` |

The four `Publish` buttons have the same name and look the same. What tells them apart is
the repo you are in, so look at the repo's name at the top of the page before you press. The
list of branches in the box is the list of that repo. A branch with the same name in another
repo is another branch.

Two things are in one place for all four programs, whichever repo you pressed the button in:

- **The tag is written into the backend repo.** The settings files are there, under
  `deploy/argocd/environments/`. So every run ends with a commit on `master` of the backend
  repo, also a run in the frontend repo or in the repo of an MCP server. The message of the
  commit names the program.
- **Argo CD has one Application for all four programs:** `data-agent-prod` for production
  and `data-agent-stage` for stage. One `SYNC` there takes along every tag that changed since
  the last one.

### What to know about branches

- **Every run names its branch.** Its line in the list of runs carries the branch, its
  summary shows it, and so does the commit in the backend repo, for example
  `[deploy] production backend image 2026.12.09-4c5d6e7 from branch feat/new-search [skip ci]`.
  The seven characters at the end of the tag are the newest commit of that branch. To see
  later what production got and from which branch: open the production file on the backend
  repo's web page and press "History".
- **The branch must contain the workflow file.** GitHub takes
  `.github/workflows/publish.yaml` from the branch you choose, not from `master`. A branch
  that was made from `master` after F2 has the file (in the other three repos: after
  Part G). An older branch has not. The box then shows a message that the workflow does not
  exist on this branch, and no green button. Merge `master` into the branch and push it.
  Nothing else has to be on the branch: the script and the settings files are always read
  from `master` of the backend repo.
- **The branch must have the new first line in its `Dockerfile`.** The `Dockerfile` comes
  from the branch too. A branch from before 2026-12-09 has the old line, and the registry
  refuses its base image (F2a). Merging `master` into the branch brings both, the workflow
  file and the line. If the branch has the workflow file already, changing the one line on
  it with the pencil does the same.
- **Only the image comes from the branch.** The chart and the settings files under
  `deploy/argocd/` are read from `master`, by the workflow and by Argo CD. A change to them
  on the branch has no effect. If the code of the branch needs a new setting, that line has
  to be on `master`, put there with the pencil ([A changed setting](#a-changed-setting)).
- **Production holds one version of each program.** The next run of `Publish` for the same
  program replaces it, whichever branch that run builds. So if production runs a working
  branch and you then publish `master` before that branch is merged, the work of the branch
  is gone from production.
- **Nothing checks the branch.** The button builds what is on it, tested or not
  (Decisions, point 12).
- **The name of the branch decides nothing.** Every branch goes into the production file.
  For a branch that only stage should run:
  [A branch that should run on stage only](#a-branch-that-should-run-on-stage-only).

### What starts a build, and what does not

Only the button `Run workflow` of `Publish` starts a build. A push starts nothing, to
`master` or to any other branch, whatever it changes. Neither does an edit with the pencil
or a commit of `data-agent-ci`.

To build again without a code change, press the button again. If the same commit was built
on the same day already, the run skips the build and only writes the tag (Decisions,
point 4).

### The new version on stage before production

The order of this guide is production first. Because the buttons change Git only, you can
still let stage run a version before production does, for a change you do not trust:

1. `Publish` as always. The new tag is in the production file. Do not press `SYNC` on
   `data-agent-prod` yet.
2. `Copy production to stage`, then `SYNC` on `data-agent-stage`. Test on stage.
3. If it is good: `SYNC` on `data-agent-prod`. If it is not: put the previous tag back into
   both files with the pencil ([Going back](#going-back)).

Between step 1 and step 3 the production file is ahead of what production runs. Any `SYNC`
on `data-agent-prod` in that time takes the new version along. And stage is not a separate
world: it shares MongoDB, the bucket and the language model with production
([What is still open](#what-is-still-open-after-this), item 6).

### A branch that should run on stage only

Added 2026-12-09.

`Publish` has one target, the production settings file. It writes the tag of the branch you
build into that file, whatever the branch is called. A branch with "stage" in its name goes
there too. There is no button that builds for stage alone.

For a branch that stage should run and production should not:

1. `Publish` for the branch. In the run's summary, write down the left tag of the line, for
   example `2026.12.07-f95e755`. That is what production runs. Do not press `SYNC` on
   `data-agent-prod`.
2. `Copy production to stage` (H2), with the program you built in the field "Which programs",
   for example `backend`. Then `SYNC` on `data-agent-stage` (H3). Stage runs the branch now.
3. Put the production file back. On `master` of the backend repo, open
   `deploy/argocd/environments/production/data-agent.yaml` with the pencil, and under the
   block of that program write the tag from step 1 into the line `tag:` again. Commit to
   `master`. The file then says again what production runs, and there is nothing to sync.

Between step 1 and step 3 the production file names the image of the branch. Any `SYNC` on
`data-agent-prod` in that time, pressed for any reason, puts the branch into production. So
do step 3 right after step 2.

Two things to know:

- **Stage keeps the branch until the next copy.** The next `Copy production to stage` for
  that program gives stage what the production file says, which is the older version again.
  If the date in the production tag is earlier than the date in the stage tag, the button
  refuses that unless the box "Allow going back to an older version" is ticked. If both tags
  have the same date, it copies without asking.
- **When the branch is good and production should get it:** press `Publish` for it again, or
  merge it into `master` and publish `master`. Then `SYNC` on `data-agent-prod`.

### Your own pushes to `master` of the backend repo

`master` of the backend repo now gets commits you did not make, one for each run. Your copy
of `master` is then behind. Before you push your own commits there, pull:

```bash
git pull origin master
```

If you forget, the push answers `rejected` and `fetch first`. Nothing is lost. Pull, then
push again. The commits of `data-agent-ci` touch only the two settings files, so they do not
collide with code.

The rule of the deploy guide still holds, and it matters more now: change the files under
`deploy/argocd/` on `master` only, never on a working branch.

### A changed setting

As before: change the line in the settings file on `master` with the pencil, then `REFRESH`
and `SYNC` on the Application of that place.

The pencil and the workflows do not get in each other's way. A workflow always starts from
the newest state of the file and changes only `tag:` lines.

### Going back

**Production.** Put the previous tag into the production file with the pencil, then
`REFRESH` and `SYNC` on `data-agent-prod`, as in the deploy guide ("Going back to the
previous version"). To find the previous tag: open
`deploy/argocd/environments/production/data-agent.yaml` on the web page and press "History".
Each commit of `data-agent-ci` shows the tag before and after. The image of the previous tag
is still in the registry, so nothing has to be built.

**Stage.** The same with the stage file and `data-agent-stage`.

`Publish` is not the tool for going back. It always builds a new image and gives it a new
tag.

### The token ran out

On the day the token of E2 ends, the step "Write the tag into the production settings" turns
red with `Authentication failed`. The image of that run is in the registry already. Only the
tag was not written.

1. Make a new token as in E2.
2. In each of the four repos: "Settings", "Secrets and variables", "Actions", click
   `GITOPS_REPO_TOKEN`, "Update", paste the new token.
3. Open the red run and press `Re-run jobs`. On the same day it finds the image in the
   registry, skips the build, and writes the tag. On a later day the date in the tag is a
   new one, so it builds once more and then writes the tag.

If Argo CD reads the backend repo with a token of yours as well (B3), that one has its own
date and its own place: Argo CD, "Settings", "Repositories".

### The registry key changed

Replace `DOCKER_PASSWORD` in the four repos the same way. If the organization provides the
key (Check 11), there is nothing for you to do.

### Switching the automation off

Nothing runs unless somebody presses a button, so there is nothing to switch off. To take a
button away: tab "Actions", click the workflow's name, the `...` button at the top right,
"Disable workflow". Nothing is deleted by that. Part A of the deploy guide and the pencil
work as before.

### A fifth program

If the data agent ever gets another program with its own image: its block in the two
settings files needs a `tag:` line, the list `PROGRAMS` at the top of
`deploy/ci/set_image_tag.py` needs its name, the list `options:` in `copy-to-stage.yaml`
needs it too, and its repo gets a copy of a `publish.yaml` with its own names in the block
`env:`.

---

## If something goes wrong

Where to look first: the run's page. Click the red step. Its last lines are the reason.

| What you see | What it means | What to do |
|---|---|---|
| No tab "Actions" in a repo | Actions is switched off for it | Check 9 |
| No button `Run workflow` | The workflow file is not on the repo's main branch, or you clicked "All workflows" and not the workflow's name | Click `Publish` in the left list. If there is no such name, the file is not at `.github/workflows/publish.yaml` on that branch |
| `Run workflow`: after you choose a branch, the box says that the workflow does not exist on it (or has no `workflow_dispatch`), and the green button is gone | That branch has no `.github/workflows/publish.yaml`. It was made before the file came to `master` | Merge `master` into the branch and push it ([What to know about branches](#what-to-know-about-branches)) |
| Production runs another version than the branch you published | `SYNC` was not pressed on `data-agent-prod` yet, or a later run of `Publish` for the same program replaced your tag | "History" of the production file shows what was written last, and from which branch. Press the button for your branch again, then `SYNC` |
| The page of the workflow shows a red message about line and column | The file is not valid any more. A line lost its indentation while pasting | Compare with the appendix. The spaces at the start of each line have to be the same |
| The run stays yellow: "Waiting for a runner to pick up this job" | No build machine with the labels `code-linux` and `code-xlarge` is allowed to work for this repo, or all are busy | Wait ten minutes. Then Check 10 |
| The job is grey, "skipped" | The repo is on `github.com`, not on the company GitHub. The workflow leaves the job out there on purpose | Nothing. If this happens on the company GitHub, tell me |
| Red before any step: "Unable to resolve action", and it names `code-actions/...` or `actions/checkout` | This repo may not use that ready-made step | "Settings", "Actions", "General": choose "Allow all actions and reusable workflows", or have the named one allowed |
| "Check the keys": `The secret ... is missing` | No secret with exactly that name in this repo | Part E. The name is in capital letters |
| "Log in to the registry": `unauthorized` or `incorrect username or password` | `DOCKER_USERNAME` or `DOCKER_PASSWORD` holds something else than what worked in `docker login` | Store both again (E1). Watch for a space at the end |
| "Prepare the build folder": `no Dockerfile in its top folder` | The repo has no `Dockerfile` | Check 12 |
| "Build the image": a line with `pip`, and `CERTIFICATE_VERIFY_FAILED`, `SSLError` or `timed out` | From the build machine, `pip` does not reach the store of Python packages the way it does from the server | Send me these lines. The defect agent's `Dockerfile` solves the same thing with three lines and a folder of certificates, and the data agent's can copy that |
| "Build the image" of the frontend: `npm ci` fails with a network or certificate error | The same, for the store of JavaScript packages | Send me the lines |
| "Build the image" of the frontend: `Module not found: Can't resolve ...` | A file the program needs is in the folder on the server but was never committed | Check 12, the row about the frontend folder. Commit and push the file |
| "Build the image": `403 Forbidden` and `download blocking policy configured in Xray`, for an image whose name starts with `docker-remote.bart.sec.samsung.net/` | The security scanner of the registry refuses to hand out the base image, which is the image named behind `FROM` in the `Dockerfile` | If the line still says `python:3.13.13`: F2a, on the branch you build. If the line is the new one, or it is the frontend's `node:22-alpine`: a freshly renewed image may be refused until the scanner has finished with it. Wait ten minutes and press `Re-run jobs` once. Still red: send me the lines |
| "Build the image": `pull access denied` or `not found`, for an image whose name starts with `docker-remote.bart.sec.samsung.net/` | The build machine cannot download the base image | Send me the line |
| "Look into the image": `Unable to find image` | The build step did not hand the image over to Docker on the build machine | Send me the lines of the build step. The files then switch to the defect agent's order: push first, look afterwards |
| "Look into the image": `The config.yaml inside the image is not the one-line file` | The image would hold a settings file with keys. It was not pushed | Tell me. Do not build by another way meanwhile |
| "Look into the image": `The folder tests is inside the image` | The list of things to keep out was not used. The image was not pushed | Send me the lines of the build step |
| "Look into the image" of the frontend: `The file .env is inside the image` | The frontend repo has no `.dockerignore`, or `.env` is not on it | Check 12, the row about `.dockerignore` |
| "Push the image": `denied` or `unauthorized` | The account may log in but not write | Use the account that pushed on 2026-12-02 (E1) |
| "Write the tag": `Authentication failed`, `could not read Username`, or `403` | `GITOPS_REPO_TOKEN` is wrong, has ended, or its owner may not write into the backend repo | [The token ran out](#the-token-ran-out) |
| "Write the tag": `Remote branch master not found` | The backend repo has no branch `master` | Tell me the branch name. It is one line, `DEPLOY_BRANCH`, in each of the five workflow files |
| "Write the tag": `deploy/ci/set_image_tag.py is not on branch master` | F1 was not done, or the file is at another path | F1 |
| "Write the tag": `there is no block 'backend:'` or `has no line 'tag:'` | The settings file was changed so that the script does not find the line. A block has to start at the very left, and its `tag:` line has to be indented | Compare the file with the one in the appendix of the deploy guide |
| "Write the tag": `protected branch` or `push declined` | `master` of the backend repo has a rule that refuses this push | Tell me the full message |
| "Write the tag": `python3: command not found` | The build machine has no Python | Tell me. The script can be replaced by two lines of shell |
| A run of `Publish` starts although nobody pressed the button | The file in `.github/workflows/` is not the one of this guide any more: it has a line `push:` | Disable the workflow at once ("Actions", `Publish`, `...`, "Disable workflow"), then compare the file with the appendix |
| You pushed code, and no run appears | That is how it is meant. A push starts nothing | Press the button ([A new version](#a-new-version)) |
| The run is green, but production still runs the old version | The run changed a line in Git and nothing in the cluster | `REFRESH`, `DIFF` and `SYNC` on `data-agent-prod` |
| A pod: `ImagePullBackOff` after a Sync | The cluster cannot download the image that was just pushed | In production, put the previous tag back first ([Going back](#going-back)). Then compare the tag in the settings file with the tag in the run's summary. If they are equal, send me the line from `EVENTS` |
| `Copy production to stage`: "Nothing was changed", and a line with "which is older than" | The production file has an older version of that program than stage. A newer tag was put on stage by hand | Only if stage should really go back to what production has: run again with the box ticked |
| `Copy production to stage`: every line says `unchanged` | Stage has these tags already | Nothing |
| Your `git push` to `master` answers `rejected` and `fetch first` | `data-agent-ci` committed after your last pull | `git pull origin master`, then push again |
| A merge into `master` complains about a file under `deploy/argocd/environments/` | The file was changed on the working branch too | Keep the version of `master` |

---

## What I could not check from here

This PC has no access to the company GitHub, the build machines, the registry or the
cluster. One workflow of this guide has run once: `Publish` of the backend repo on
2026-12-09, as far as the start of "Build the image". Everything behind that point, and
everything in the other three repos, is still a conclusion from the files you gave me.

1. **That your four repos may use the build machines** with the labels `code-linux` and
   `code-xlarge`. Answered for the backend repo on 2026-12-09: yes. The other three show it
   in Part G.
2. **That the four ready-made steps are allowed in your repos.** Answered for the backend
   repo on 2026-12-09: all four were downloaded, and the builder and the login worked. The
   build step started but did not finish, so its setting `load` (point 4) is still unproven.
3. **That the build machines reach the stores of Python and JavaScript packages.** The
   server does, since you built there. The defect agent's `Dockerfile` carries the company's
   certificates for this, and the data agent's has nothing like it. If a build fails, this
   is the first place I would look. The row is in
   [If something goes wrong](#if-something-goes-wrong).
4. **One setting I added to a ready-made step.** The defect agent lets the build step push
   the image directly. Here the build step keeps the image on the build machine (`load`),
   so that it can be looked into first, and a plain `docker push` follows. Both are normal
   uses of that step, and the defect agent's production workflow runs `docker run` and
   `docker push` on the same machines. This exact combination has not run there.
5. **What the repos of the frontend and the two MCP servers are called on the company
   GitHub and who owns them.** The files do not need either. Their branch is `master`
   (Check 9).
6. **Whether the `Dockerfile` of each Python program is committed in the company repo.** On
   this PC it is. On the server A2 to A4 took it from beside the code folder. Check 12. For
   the backend repo the run of 2026-12-09 answered it: the `Dockerfile` is there.
7. **Whether everything the frontend needs is committed.** Check 12.
8. **The names of buttons and menus** on your GitHub and your Argo CD. They differ a little
   between versions. I wrote the ones I know and the older name where I know one.
9. **That `[skip ci]` is understood by your GitHub.** Nothing depends on it today, because
   no workflow starts on a push (Decisions, point 6).
10. **That nothing refuses a commit pushed with your token under the name `data-agent-ci`.**
    The defect agent does the same with `defect-studio-ci`.
11. **Building another branch than `master`.** That the box of `Run workflow` lists the
    repo's branches, and that a run started for a branch downloads that branch, is how
    GitHub and `actions/checkout` work, and the defect agent's workflow has the same button.
    I have not seen it run on your GitHub. The first time you use it, compare the seven
    characters at the end of the tag with the newest commit of your branch.
12. **The folder `deploy/argocd/` on this PC is not what the company repo has.** Yours has the
    `nodeSelector` lines and newer production tags. This guide changes nothing in that
    folder, and the workflows read the company's files, so it does not matter here. I did
    not bring this PC's copy up to date.
13. **That the registry hands out the new base image** `python:3.13-slim`, and the
    frontend's `node:22-alpine`. The scanner of the registry decides that, and I cannot ask
    it from here (F2a). Nor could I run an image built on the new base, because this PC has
    no Docker.

What I did check on this PC, on 2026-12-08, with the files as they are now:

- All five workflow files are valid YAML. Every block of shell commands in them passes the
  shell's own syntax check. Each copy in the appendix equals its file.
- The step "Write the tag into the production settings" of all four `publish.yaml` files and
  the whole step of `Copy production to stage`, with their exact text from the files,
  against a throwaway Git repo on this PC in place of the company address:
  - `Publish`: one commit with one changed line in the production file, the branch in its
    message, and the stage file untouched;
  - the same tag a second time: no commit;
  - `Copy production to stage` with `all`: one commit with four changed lines in the stage
    file, and afterwards both files have the same four tags;
  - the same a second time: four lines say `unchanged`, and no commit;
  - stage has a newer tag than production: the step refuses, names the program and changes
    nothing. With the box ticked it copies;
  - a missing token: the step stops with the message from the table.
- The script on its own, on files with Windows line endings: it changes the `tag:` lines
  and nothing else, and it refuses an unknown program and an unknown option.

Checked on this PC on 2026-12-09, for the new base image (F2a):

- For each of the three Python programs, every package of `requirements_py313_prod.txt`
  together with everything it pulls in (backend 166 packages, MongoDB MCP server 69, Milvus
  MCP server 94) exists ready-made for Linux and Python 3.13. Nothing has to be compiled, so
  the build needs no compiler, which the small image does not have.
- None of these packages is one that needs extra Linux libraries for pictures or windows.
- The code of the three programs starts no other program.
- For the two MCP servers this was done with their folders on this PC. I assume they are
  what the company repos have.
- Not done: building or running the image. This PC has no Docker.

Checked before the order was turned around and not repeated, because those lines of the
files did not change: somebody else pushes in the middle of the step (it starts again and
both changes are kept), a missing script, settings files without comments, and branch names
with a slash or with characters a shell could trip over.

---

## What is still open after this

1. **The token is personal, ends on a date, and can do more than it needs.** It writes a tag
   into one repo, but it may change every repo you can change, and everyone who may change
   a workflow in one of the four repos could misuse it. The lasting answer is a token of a
   shared team account that may write into the backend repo only. The same holds for the
   token Argo CD may be reading with (deploy guide, What is still open, item 3).
2. **No tests before the build** (Decisions, point 12). The first step would be to repair
   the one failing backend test, the second a `pytest` step before "Build the image". With
   production first this weighs more than before: nothing checks a branch before production
   gets it.
3. **Both places still need your click in Argo CD.** It can be made automatic the way the
   defect agent does it. That needs a key for Argo CD stored in the backend repo and a
   longer workflow. For production the click is also the last look before a version goes
   live, so I would keep it.
4. **Old images stay in the registry.** Every build adds one. The DICE repo has a workflow
   that cleans its own (`jfrog-docker-cleanup.yml`). Nothing cleans the data agent's.
5. **Nobody is told when a run fails,** except by the mail GitHub sends to the person who
   pressed the button. A red run of `Publish` means the production file did not change, so nothing breaks,
   but the new version is not there either.
6. **Stage and production still share MongoDB, the bucket and the language model** (deploy
   guide, "What stage shares with production"). So stage is not a safe place for
   trying something that writes data.
7. **The two Applications are not in Git as live objects.** Unchanged from the deploy guide
   (item 4 there).
8. **The folders and containers on `10.240.35.180`** are not needed for building any more.
   Whether to keep the code folders there is yours to decide. Part A still works as long as
   they exist.
9. **A version reaches production without having run anywhere before.** That is the order
   you chose (Decisions, point 5). For a single change you do not trust,
   [The new version on stage before production](#the-new-version-on-stage-before-production)
   is the way around it.

---

## Appendix: every file

The same six files are in this repo, in `deploy/ci/` and `deploy/github-actions/`. The table
in [All names in one place](#all-names-in-one-place) says where each one goes.

The three `publish.yaml` files of the Python programs are the same except for the comment at
the top and a few lines with names: the group under `concurrency:`, the block `env:`, and the
name of the builder.

### `deploy/ci/set_image_tag.py`

Goes into the backend repo, branch `master`, under the same path (F1).

````python
# Writes image tags into the data agent's settings files
# (deploy/argocd/environments/<environment>/data-agent.yaml).
#
# Used by the GitHub Actions workflows "Publish" (in each of the four repos)
# and "Copy production to stage" (in the backend repo). They run the copy of
# this file that is on branch master of the backend repo.
# Guide: docs/data-agent-github-actions-2026-12-07.md
#
#   python3 set_image_tag.py show <file>
#   python3 set_image_tag.py set  <file> <program> <tag>
#   python3 set_image_tag.py copy <from file> <to file> <programs> [--allow-older]
#
# <program> is the name of a block in the file: backend, frontend, mongodbMcp
# or milvusMcp. <programs> is "all", or several of them with commas between.
# "copy" gives the second file the tags of the first one.
#
# Only the  tag: "..."  line of a block is changed. Every other line, and
# every comment, stays as it is. Needs nothing but Python 3.6 or newer.

import io
import os
import re
import sys

PROGRAMS = ["backend", "frontend", "mongodbMcp", "milvusMcp"]

TAG_PATTERN = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}$")
DATED_TAG_PATTERN = re.compile(r"^(\d{4}\.\d{2}\.\d{2})-")
TAG_LINE_PATTERN = re.compile(r"""^(\s+)tag:[ \t]*(?:"([^"]*)"|'([^']*)'|([^\s#]*))(.*)$""")


class TagError(Exception):
    pass


def read_lines(path):
    # newline="" keeps the line endings of the file exactly as they are.
    with io.open(path, "r", encoding="utf-8", newline="") as file:
        return file.read().splitlines(True)


def write_lines(path, lines):
    with io.open(path, "w", encoding="utf-8", newline="") as file:
        file.write("".join(lines))


def find_tag_line(lines, program, path):
    """Returns the index of the tag line directly below `<program>:`."""
    start = None
    for index, line in enumerate(lines):
        if re.match(r"^" + re.escape(program) + r":\s*(#.*)?$", line.rstrip("\r\n")):
            start = index
            break
    if start is None:
        raise TagError(f"{path}: there is no block '{program}:'")

    child_indent = None
    for index in range(start + 1, len(lines)):
        text = lines[index].rstrip("\r\n")
        if not text.strip() or text.lstrip().startswith("#"):
            continue
        if not text.startswith((" ", "\t")):
            break  # the next block starts here
        indent = len(text) - len(text.lstrip())
        if child_indent is None:
            child_indent = indent
        if indent == child_indent and TAG_LINE_PATTERN.match(text):
            return index
    raise TagError(f"{path}: the block '{program}:' has no line 'tag:'")


def get_tag(lines, program, path):
    match = TAG_LINE_PATTERN.match(lines[find_tag_line(lines, program, path)].rstrip("\r\n"))
    return next((group for group in match.groups()[1:4] if group is not None), "")


def set_tag(lines, program, tag, path):
    """Changes the tag of one program. Returns the tag that was there before."""
    if not TAG_PATTERN.match(tag):
        raise TagError(f"'{tag}' is not a valid image tag")
    index = find_tag_line(lines, program, path)
    text = lines[index].rstrip("\r\n")
    ending = lines[index][len(text):]
    match = TAG_LINE_PATTERN.match(text)
    old_tag = next((group for group in match.groups()[1:4] if group is not None), "")
    lines[index] = f'{match.group(1)}tag: "{tag}"{match.group(5)}{ending}'
    return old_tag


def is_older(tag, other_tag):
    """True when both tags start with a date and the date of `tag` is the earlier one."""
    date = DATED_TAG_PATTERN.match(tag)
    other_date = DATED_TAG_PATTERN.match(other_tag)
    if not date or not other_date:
        return False
    return date.group(1) < other_date.group(1)


def parse_programs(text):
    if text.strip() == "all":
        return list(PROGRAMS)
    programs = [name.strip() for name in text.split(",") if name.strip()]
    unknown = [name for name in programs if name not in PROGRAMS]
    if unknown or not programs:
        raise TagError(f"'{text}' is not 'all' and not a list of: {', '.join(PROGRAMS)}")
    return programs


def show(path):
    lines = read_lines(path)
    for program in PROGRAMS:
        print(f"{program:<11} {get_tag(lines, program, path) or '(empty)'}")


def set_one(path, program, tag):
    if program not in PROGRAMS:
        raise TagError(f"'{program}' is not one of: {', '.join(PROGRAMS)}")
    lines = read_lines(path)
    old_tag = set_tag(lines, program, tag, path)
    if old_tag == tag:
        print(f"{program:<11} already {tag}")
        return
    write_lines(path, lines)
    print(f"{program:<11} {old_tag or '(empty)'} -> {tag}")


def place_of(path):
    """The name of the folder the file is in: "production" or "stage"."""
    return os.path.basename(os.path.dirname(os.path.abspath(path))) or path


def copy(source_path, target_path, programs_text, allow_older):
    """Gives the target file the tags that the source file has."""
    programs = parse_programs(programs_text)
    source = place_of(source_path)
    target = place_of(target_path)
    source_lines = read_lines(source_path)
    target_lines = read_lines(target_path)

    # Look at everything first, so that either all programs change or none.
    changes = []
    problems = []
    for program in programs:
        source_tag = get_tag(source_lines, program, source_path)
        target_tag = get_tag(target_lines, program, target_path)
        if not source_tag:
            problems.append(f"{program}: {source} has no tag")
        elif is_older(source_tag, target_tag) and not allow_older:
            problems.append(
                f"{program}: {source} has {source_tag}, which is older than the {target_tag} of {target}"
            )
        changes.append((program, target_tag, source_tag))
    if problems:
        raise TagError(
            "Nothing was changed.\n  " + "\n  ".join(problems)
            + "\nIf an older version is what you want, tick 'Allow going back to an older version'."
        )

    for program, target_tag, source_tag in changes:
        if target_tag == source_tag:
            print(f"{program:<11} unchanged ({source_tag})")
            continue
        set_tag(target_lines, program, source_tag, target_path)
        print(f"{program:<11} {target_tag or '(empty)'} -> {source_tag}")
    write_lines(target_path, target_lines)


def main(arguments):
    try:
        if len(arguments) == 2 and arguments[0] == "show":
            show(arguments[1])
        elif len(arguments) == 4 and arguments[0] == "set":
            set_one(arguments[1], arguments[2], arguments[3])
        elif len(arguments) in (4, 5) and arguments[0] == "copy":
            if len(arguments) == 5 and arguments[4] != "--allow-older":
                raise TagError(f"unknown option '{arguments[4]}'")
            copy(arguments[1], arguments[2], arguments[3], len(arguments) == 5)
        else:
            raise TagError(
                "usage: set_image_tag.py show <file> | set <file> <program> <tag> | "
                "copy <from file> <to file> <programs> [--allow-older]"
            )
    except (TagError, IOError) as error:
        print(f"set_image_tag.py: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
````

### `deploy/github-actions/backend/publish.yaml`

Goes into the backend repo, branch `master`, as `.github/workflows/publish.yaml` (F2).

````yaml
# Publish: builds the backend image, pushes it to the registry, and writes
# the new tag into the production settings file of the data agent.
#
# This file belongs into the backend repo on the company GitHub, as
#   .github/workflows/publish.yaml
# Guide: docs/data-agent-github-actions-2026-12-07.md
#
# It never starts by itself. It has a button: "Actions", "Publish",
# "Run workflow". The box of the button asks which branch to build.
# It changes one file in Git and nothing in the cluster. Production changes
# when you press SYNC on data-agent-prod in Argo CD afterwards.

name: Publish

on:
  workflow_dispatch:

permissions:
  contents: read

# Two runs of this workflow never work at the same time. The second one waits.
concurrency:
  group: data-agent-publish-backend
  cancel-in-progress: false

env:
  REGISTRY: dice-docker-local.bart.sec.samsung.net
  IMAGE: dice-docker-local.bart.sec.samsung.net/cosmo-data-agent-backend
  # The folder name the Dockerfile expects (COPY ./cosmo-data-agent-backend ...).
  CODE_DIR: cosmo-data-agent-backend
  # The one line of the config.yaml inside the image.
  SERVER_PORT: "18080"
  # The block of the settings file that gets the tag.
  PROGRAM: backend
  # Where the settings files are: the backend repo, branch master.
  DEPLOY_REPO: GT8-AutomationVision/cosmo-data-agent-backend
  DEPLOY_BRANCH: master
  VALUES_FILE: deploy/argocd/environments/production/data-agent.yaml
  # The Argo CD Application that reads this file.
  APPLICATION: data-agent-prod

jobs:
  publish:
    # Only on the company GitHub. A copy of this repo on github.com has no
    # build machines, so there the job is skipped.
    if: github.server_url != 'https://github.com'
    # The build machines of the company, the same ones the defect agent uses.
    runs-on: [code-linux, code-xlarge]
    timeout-minutes: 45
    steps:
      - name: Check the keys
        env:
          DOCKER_USERNAME: ${{ secrets.DOCKER_USERNAME }}
          DOCKER_PASSWORD: ${{ secrets.DOCKER_PASSWORD }}
          GITOPS_REPO_TOKEN: ${{ secrets.GITOPS_REPO_TOKEN }}
        run: |
          set -euo pipefail
          missing=0
          for key in DOCKER_USERNAME DOCKER_PASSWORD GITOPS_REPO_TOKEN; do
            if [ -z "${!key}" ]; then
              echo "::error::The secret $key is missing in this repo (guide, Part E)"
              missing=1
            fi
          done
          exit "$missing"

      - name: Get the code
        uses: actions/checkout@v4
        with:
          path: ${{ env.CODE_DIR }}

      - name: Name the image
        id: tag
        run: |
          set -euo pipefail
          # The date in Korea, then the commit. The same form as the tags made by hand.
          TAG="$(TZ=Asia/Seoul date +%Y.%m.%d)-$(git -C "$CODE_DIR" rev-parse --short=7 HEAD)"
          echo "tag=$TAG" >> "$GITHUB_OUTPUT"
          echo "Image: $IMAGE:$TAG"

      - name: Set up the builder
        uses: code-actions/docker-setup-buildx-action@v3
        with:
          name: data-agent-backend-${{ github.run_id }}
          driver: docker-container
          use: true

      - name: Log in to the registry
        uses: code-actions/docker-login-action@v1
        with:
          registry: ${{ env.REGISTRY }}
          username: ${{ secrets.DOCKER_USERNAME }}
          password: ${{ secrets.DOCKER_PASSWORD }}

      # A tag is never used for other content. If this commit was built today
      # already, the image in the registry is kept and only the tag is written.
      - name: Look whether the registry has this tag already
        id: registry
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          if docker buildx imagetools inspect "$IMAGE:$TAG" > /dev/null 2>&1; then
            echo "found=true" >> "$GITHUB_OUTPUT"
            echo "$IMAGE:$TAG is in the registry already. It is not built again."
          else
            echo "found=false" >> "$GITHUB_OUTPUT"
            echo "$IMAGE:$TAG is not in the registry yet. It is built now."
          fi

      # The same build folder as in Part A of the deploy guide: the code in a
      # folder of its own, a config.yaml of one line beside it, and a list of
      # things that stay out of the image.
      - name: Prepare the build folder
        if: steps.registry.outputs.found != 'true'
        run: |
          set -euo pipefail
          if [ ! -f "$CODE_DIR/Dockerfile" ]; then
            echo "::error::This repo has no Dockerfile in its top folder (guide, Check 12)"
            exit 1
          fi
          echo "server_port: $SERVER_PORT" > config.yaml
          cat > .dockerignore <<'EOF'
          **/.git
          **/.github
          **/__pycache__
          **/logs
          **/tests
          **/docs
          */temp
          */deploy
          */config.yaml
          */DEPLOY*
          */ARGOCD*
          */defect-studio-backend-service
          */defect-studio-train-service
          */mvp-vision-ai-platform
          */argocd-application-repository
          EOF

      - name: Build the image
        if: steps.registry.outputs.found != 'true'
        uses: code-actions/docker-build-push-action@v5
        with:
          context: .
          file: ${{ env.CODE_DIR }}/Dockerfile
          # Keep the image on the build machine for now. It is pushed two steps later.
          load: true
          push: false
          tags: ${{ env.IMAGE }}:${{ steps.tag.outputs.tag }}

      # Before the image leaves the build machine: it must hold the one-line
      # config.yaml and nothing from the exclude list. The content of the file
      # is never printed, in case it is the wrong one.
      - name: Look into the image
        if: steps.registry.outputs.found != 'true'
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          set -euo pipefail
          inside="$(docker run --rm "$IMAGE:$TAG" cat config.yaml)"
          if [ "$inside" != "server_port: $SERVER_PORT" ]; then
            echo "::error::The config.yaml inside the image is not the one-line file. The image is not pushed."
            exit 1
          fi
          if docker run --rm "$IMAGE:$TAG" test -e tests; then
            echo "::error::The folder tests is inside the image, so the exclude list was not used. The image is not pushed."
            exit 1
          fi
          echo "config.yaml has its one line, and the exclude list was used."

      - name: Push the image
        if: steps.registry.outputs.found != 'true'
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          set -euo pipefail
          docker push "$IMAGE:$TAG"

      - name: Write the tag into the production settings
        env:
          TAG: ${{ steps.tag.outputs.tag }}
          # The branch this run builds. It goes into the commit message and the summary.
          BRANCH: ${{ github.ref_name }}
          GITOPS_REPO_TOKEN: ${{ secrets.GITOPS_REPO_TOKEN }}
        run: |
          set -euo pipefail
          work="$RUNNER_TEMP/deploy-repo"
          rm -rf "$work"
          git clone --quiet --branch "$DEPLOY_BRANCH" \
            "https://x-access-token:${GITOPS_REPO_TOKEN}@github.sec.samsung.net/${DEPLOY_REPO}.git" "$work"
          cd "$work"
          if [ ! -f deploy/ci/set_image_tag.py ]; then
            echo "::error::deploy/ci/set_image_tag.py is not on branch $DEPLOY_BRANCH of $DEPLOY_REPO (guide, F1)"
            exit 1
          fi
          git config user.name "data-agent-ci"
          git config user.email "data-agent-ci@noreply.sec.samsung.net"
          # Another workflow may write into the same file at the same moment.
          # Then the push is refused, and this loop starts again from the newest state.
          for attempt in 1 2 3 4 5; do
            git fetch --quiet origin "$DEPLOY_BRANCH"
            git reset --quiet --hard "origin/$DEPLOY_BRANCH"
            python3 deploy/ci/set_image_tag.py set "$VALUES_FILE" "$PROGRAM" "$TAG" | tee "$RUNNER_TEMP/change.txt"
            if git diff --quiet; then
              echo "The settings file has this tag already. Nothing to commit."
              break
            fi
            # "[skip ci]" tells GitHub not to start any workflow for this commit.
            git commit --quiet --all --message "[deploy] production $PROGRAM image $TAG from branch ${BRANCH:-unknown} [skip ci]"
            if git push --quiet origin "HEAD:$DEPLOY_BRANCH"; then
              echo "Committed to $DEPLOY_BRANCH: $(git rev-parse --short=7 HEAD)"
              break
            fi
            if [ "$attempt" = 5 ]; then
              echo "::error::Could not push to $DEPLOY_BRANCH of $DEPLOY_REPO after 5 tries"
              exit 1
            fi
            sleep 3
          done
          {
            echo "### Production settings file"
            echo
            echo "Branch: \`${BRANCH:-unknown}\`"
            echo
            echo "Image: \`$IMAGE:$TAG\`"
            echo
            echo '```'
            cat "$RUNNER_TEMP/change.txt"
            echo '```'
            echo
            echo "Nothing has changed in the cluster yet. Next: Argo CD, $APPLICATION, REFRESH, DIFF, SYNC."
          } >> "$GITHUB_STEP_SUMMARY"

      - name: Tidy up the build machine
        if: always()
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          rm -rf "$RUNNER_TEMP/deploy-repo"
          if [ -n "$TAG" ]; then
            docker rmi "$IMAGE:$TAG" > /dev/null 2>&1 || true
          fi
````

### `deploy/github-actions/backend/copy-to-stage.yaml`

Goes into the backend repo, branch `master`, as `.github/workflows/copy-to-stage.yaml` (H1).

````yaml
# Copy production to stage: copies image tags from the production settings
# file into the stage settings file of the data agent.
#
# This file belongs into the backend repo on the company GitHub, as
#   .github/workflows/copy-to-stage.yaml
# Guide: docs/data-agent-github-actions-2026-12-07.md
#
# It never starts by itself. It has a button: "Actions", "Copy production to
# stage", "Run workflow". It changes one file in Git and nothing in the
# cluster. Stage changes when you press SYNC on data-agent-stage in Argo CD
# afterwards.

name: Copy production to stage
run-name: Copy production to stage (${{ inputs.programs }})

on:
  workflow_dispatch:
    inputs:
      programs:
        description: 'Which programs get the version that production has'
        required: true
        default: all
        type: choice
        options:
          - all
          - backend
          - frontend
          - mongodbMcp
          - milvusMcp
      allow_older:
        description: 'Allow going back to an older version'
        required: false
        default: false
        type: boolean

permissions:
  contents: read

concurrency:
  group: data-agent-copy-to-stage
  cancel-in-progress: false

env:
  # Where the settings files are: the backend repo, branch master.
  DEPLOY_REPO: GT8-AutomationVision/cosmo-data-agent-backend
  DEPLOY_BRANCH: master
  PRODUCTION_FILE: deploy/argocd/environments/production/data-agent.yaml
  STAGE_FILE: deploy/argocd/environments/stage/data-agent.yaml

jobs:
  copy:
    # Only on the company GitHub. A copy of this repo on github.com has no
    # build machines, so there the job is skipped.
    if: github.server_url != 'https://github.com'
    # The build machines of the company, the same ones the defect agent uses.
    runs-on: [code-linux, code-xlarge]
    timeout-minutes: 10
    steps:
      - name: Copy the tags from production to stage
        env:
          PROGRAMS: ${{ inputs.programs }}
          ALLOW_OLDER: ${{ inputs.allow_older }}
          GITOPS_REPO_TOKEN: ${{ secrets.GITOPS_REPO_TOKEN }}
        run: |
          set -euo pipefail
          if [ -z "$GITOPS_REPO_TOKEN" ]; then
            echo "::error::The secret GITOPS_REPO_TOKEN is missing in this repo (guide, Part E)"
            exit 1
          fi
          option=""
          if [ "$ALLOW_OLDER" = "true" ]; then
            option="--allow-older"
          fi
          work="$RUNNER_TEMP/deploy-repo"
          rm -rf "$work"
          git clone --quiet --branch "$DEPLOY_BRANCH" \
            "https://x-access-token:${GITOPS_REPO_TOKEN}@github.sec.samsung.net/${DEPLOY_REPO}.git" "$work"
          cd "$work"
          if [ ! -f deploy/ci/set_image_tag.py ]; then
            echo "::error::deploy/ci/set_image_tag.py is not on branch $DEPLOY_BRANCH of $DEPLOY_REPO (guide, F1)"
            exit 1
          fi
          git config user.name "data-agent-ci"
          git config user.email "data-agent-ci@noreply.sec.samsung.net"
          # A Publish workflow may write into the production file at the same moment.
          # Then the push is refused, and this loop starts again from the newest state.
          for attempt in 1 2 3 4 5; do
            git fetch --quiet origin "$DEPLOY_BRANCH"
            git reset --quiet --hard "origin/$DEPLOY_BRANCH"
            if ! python3 deploy/ci/set_image_tag.py copy "$PRODUCTION_FILE" "$STAGE_FILE" "$PROGRAMS" $option \
              > "$RUNNER_TEMP/change.txt" 2> "$RUNNER_TEMP/problem.txt"; then
              # The script refused, for example because production has an older version.
              cat "$RUNNER_TEMP/problem.txt"
              {
                echo "### Nothing was changed"
                echo
                echo '```'
                cat "$RUNNER_TEMP/problem.txt"
                echo '```'
              } >> "$GITHUB_STEP_SUMMARY"
              echo "::error::Nothing was changed. The reason is in the lines above and on the summary page."
              exit 1
            fi
            cat "$RUNNER_TEMP/change.txt"
            if git diff --quiet; then
              echo "Stage has these tags already. Nothing to commit."
              break
            fi
            # "[skip ci]" tells GitHub not to start any workflow for this commit.
            git commit --quiet --all --message "[deploy] stage gets the production version of: $PROGRAMS [skip ci]"
            if git push --quiet origin "HEAD:$DEPLOY_BRANCH"; then
              echo "Committed to $DEPLOY_BRANCH: $(git rev-parse --short=7 HEAD)"
              break
            fi
            if [ "$attempt" = 5 ]; then
              echo "::error::Could not push to $DEPLOY_BRANCH of $DEPLOY_REPO after 5 tries"
              exit 1
            fi
            sleep 3
          done
          {
            echo "### Stage settings file"
            echo
            echo '```'
            cat "$RUNNER_TEMP/change.txt"
            echo '```'
            echo
            echo "Nothing has changed in the cluster yet. Next: Argo CD, data-agent-stage, REFRESH, DIFF, SYNC."
          } >> "$GITHUB_STEP_SUMMARY"

      - name: Tidy up the build machine
        if: always()
        run: rm -rf "$RUNNER_TEMP/deploy-repo"
````

### `deploy/github-actions/frontend/publish.yaml`

Goes into the frontend repo as `.github/workflows/publish.yaml` (G1).

````yaml
# Publish: builds the frontend image, pushes it to the registry, and writes
# the new tag into the production settings file of the data agent.
#
# This file belongs into the frontend repo on the company GitHub, as
#   .github/workflows/publish.yaml
# Guide: docs/data-agent-github-actions-2026-12-07.md (in the backend repo)
#
# It never starts by itself. It has a button: "Actions", "Publish",
# "Run workflow". The box of the button asks which branch to build.
# It changes one file in Git and nothing in the cluster. Production changes
# when you press SYNC on data-agent-prod in Argo CD afterwards.

name: Publish

on:
  workflow_dispatch:

permissions:
  contents: read

# Two runs of this workflow never work at the same time. The second one waits.
concurrency:
  group: data-agent-publish-frontend
  cancel-in-progress: false

env:
  REGISTRY: dice-docker-local.bart.sec.samsung.net
  IMAGE: dice-docker-local.bart.sec.samsung.net/cosmo-data-agent-frontend
  # The block of the settings file that gets the tag.
  PROGRAM: frontend
  # Where the settings files are: the backend repo, branch master.
  DEPLOY_REPO: GT8-AutomationVision/cosmo-data-agent-backend
  DEPLOY_BRANCH: master
  VALUES_FILE: deploy/argocd/environments/production/data-agent.yaml
  # The Argo CD Application that reads this file.
  APPLICATION: data-agent-prod

jobs:
  publish:
    # Only on the company GitHub. A copy of this repo on github.com has no
    # build machines, so there the job is skipped.
    if: github.server_url != 'https://github.com'
    # The build machines of the company, the same ones the defect agent uses.
    runs-on: [code-linux, code-xlarge]
    timeout-minutes: 45
    steps:
      - name: Check the keys
        env:
          DOCKER_USERNAME: ${{ secrets.DOCKER_USERNAME }}
          DOCKER_PASSWORD: ${{ secrets.DOCKER_PASSWORD }}
          GITOPS_REPO_TOKEN: ${{ secrets.GITOPS_REPO_TOKEN }}
        run: |
          set -euo pipefail
          missing=0
          for key in DOCKER_USERNAME DOCKER_PASSWORD GITOPS_REPO_TOKEN; do
            if [ -z "${!key}" ]; then
              echo "::error::The secret $key is missing in this repo (guide, Part E)"
              missing=1
            fi
          done
          exit "$missing"

      - name: Get the code
        uses: actions/checkout@v4

      - name: Name the image
        id: tag
        run: |
          set -euo pipefail
          for needed in Dockerfile .dockerignore; do
            if [ ! -f "$needed" ]; then
              echo "::error::This repo has no $needed in its top folder (guide, Check 12)"
              exit 1
            fi
          done
          # The date in Korea, then the commit. The same form as the tags made by hand.
          TAG="$(TZ=Asia/Seoul date +%Y.%m.%d)-$(git rev-parse --short=7 HEAD)"
          echo "tag=$TAG" >> "$GITHUB_OUTPUT"
          echo "Image: $IMAGE:$TAG"

      - name: Set up the builder
        uses: code-actions/docker-setup-buildx-action@v3
        with:
          name: data-agent-frontend-${{ github.run_id }}
          driver: docker-container
          use: true

      - name: Log in to the registry
        uses: code-actions/docker-login-action@v1
        with:
          registry: ${{ env.REGISTRY }}
          username: ${{ secrets.DOCKER_USERNAME }}
          password: ${{ secrets.DOCKER_PASSWORD }}

      # A tag is never used for other content. If this commit was built today
      # already, the image in the registry is kept and only the tag is written.
      - name: Look whether the registry has this tag already
        id: registry
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          if docker buildx imagetools inspect "$IMAGE:$TAG" > /dev/null 2>&1; then
            echo "found=true" >> "$GITHUB_OUTPUT"
            echo "$IMAGE:$TAG is in the registry already. It is not built again."
          else
            echo "found=false" >> "$GITHUB_OUTPUT"
            echo "$IMAGE:$TAG is not in the registry yet. It is built now."
          fi

      # A plain build, without build arguments: it is made for the path
      # /data-agent, which stage and production both use.
      - name: Build the image
        if: steps.registry.outputs.found != 'true'
        uses: code-actions/docker-build-push-action@v5
        with:
          context: .
          # Keep the image on the build machine for now. It is pushed two steps later.
          load: true
          push: false
          tags: ${{ env.IMAGE }}:${{ steps.tag.outputs.tag }}

      # Before the image leaves the build machine: the program must be in it,
      # and the local settings file .env must not.
      - name: Look into the image
        if: steps.registry.outputs.found != 'true'
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          set -euo pipefail
          files="$(docker run --rm "$IMAGE:$TAG" ls -a)"
          if ! grep -qxF 'server.js' <<< "$files"; then
            echo "::error::There is no server.js inside the image. The image is not pushed."
            exit 1
          fi
          if grep -qxF '.env' <<< "$files"; then
            echo "::error::The file .env is inside the image. The image is not pushed."
            exit 1
          fi
          echo "server.js is in the image, and .env is not."

      - name: Push the image
        if: steps.registry.outputs.found != 'true'
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          set -euo pipefail
          docker push "$IMAGE:$TAG"

      - name: Write the tag into the production settings
        env:
          TAG: ${{ steps.tag.outputs.tag }}
          # The branch this run builds. It goes into the commit message and the summary.
          BRANCH: ${{ github.ref_name }}
          GITOPS_REPO_TOKEN: ${{ secrets.GITOPS_REPO_TOKEN }}
        run: |
          set -euo pipefail
          work="$RUNNER_TEMP/deploy-repo"
          rm -rf "$work"
          git clone --quiet --branch "$DEPLOY_BRANCH" \
            "https://x-access-token:${GITOPS_REPO_TOKEN}@github.sec.samsung.net/${DEPLOY_REPO}.git" "$work"
          cd "$work"
          if [ ! -f deploy/ci/set_image_tag.py ]; then
            echo "::error::deploy/ci/set_image_tag.py is not on branch $DEPLOY_BRANCH of $DEPLOY_REPO (guide, F1)"
            exit 1
          fi
          git config user.name "data-agent-ci"
          git config user.email "data-agent-ci@noreply.sec.samsung.net"
          # Another workflow may write into the same file at the same moment.
          # Then the push is refused, and this loop starts again from the newest state.
          for attempt in 1 2 3 4 5; do
            git fetch --quiet origin "$DEPLOY_BRANCH"
            git reset --quiet --hard "origin/$DEPLOY_BRANCH"
            python3 deploy/ci/set_image_tag.py set "$VALUES_FILE" "$PROGRAM" "$TAG" | tee "$RUNNER_TEMP/change.txt"
            if git diff --quiet; then
              echo "The settings file has this tag already. Nothing to commit."
              break
            fi
            # "[skip ci]" tells GitHub not to start any workflow for this commit.
            git commit --quiet --all --message "[deploy] production $PROGRAM image $TAG from branch ${BRANCH:-unknown} [skip ci]"
            if git push --quiet origin "HEAD:$DEPLOY_BRANCH"; then
              echo "Committed to $DEPLOY_BRANCH: $(git rev-parse --short=7 HEAD)"
              break
            fi
            if [ "$attempt" = 5 ]; then
              echo "::error::Could not push to $DEPLOY_BRANCH of $DEPLOY_REPO after 5 tries"
              exit 1
            fi
            sleep 3
          done
          {
            echo "### Production settings file"
            echo
            echo "Branch: \`${BRANCH:-unknown}\`"
            echo
            echo "Image: \`$IMAGE:$TAG\`"
            echo
            echo '```'
            cat "$RUNNER_TEMP/change.txt"
            echo '```'
            echo
            echo "Nothing has changed in the cluster yet. Next: Argo CD, $APPLICATION, REFRESH, DIFF, SYNC."
          } >> "$GITHUB_STEP_SUMMARY"

      - name: Tidy up the build machine
        if: always()
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          rm -rf "$RUNNER_TEMP/deploy-repo"
          if [ -n "$TAG" ]; then
            docker rmi "$IMAGE:$TAG" > /dev/null 2>&1 || true
          fi
````

### `deploy/github-actions/mongodb-mcp/publish.yaml`

Goes into the repo of the MongoDB MCP server as `.github/workflows/publish.yaml` (G2).

````yaml
# Publish: builds the MongoDB MCP server image, pushes it to the registry, and writes
# the new tag into the production settings file of the data agent.
#
# This file belongs into the repo of the MongoDB MCP server on the company GitHub, as
#   .github/workflows/publish.yaml
# Guide: docs/data-agent-github-actions-2026-12-07.md
#
# It never starts by itself. It has a button: "Actions", "Publish",
# "Run workflow". The box of the button asks which branch to build.
# It changes one file in Git and nothing in the cluster. Production changes
# when you press SYNC on data-agent-prod in Argo CD afterwards.

name: Publish

on:
  workflow_dispatch:

permissions:
  contents: read

# Two runs of this workflow never work at the same time. The second one waits.
concurrency:
  group: data-agent-publish-mongodb-mcp
  cancel-in-progress: false

env:
  REGISTRY: dice-docker-local.bart.sec.samsung.net
  IMAGE: dice-docker-local.bart.sec.samsung.net/cosmo-mongodb-mcp-server
  # The folder name the Dockerfile expects (COPY ./cosmo-mongodb-mcp-server ...).
  CODE_DIR: cosmo-mongodb-mcp-server
  # The one line of the config.yaml inside the image.
  SERVER_PORT: "10420"
  # The block of the settings file that gets the tag.
  PROGRAM: mongodbMcp
  # Where the settings files are: the backend repo, branch master.
  DEPLOY_REPO: GT8-AutomationVision/cosmo-data-agent-backend
  DEPLOY_BRANCH: master
  VALUES_FILE: deploy/argocd/environments/production/data-agent.yaml
  # The Argo CD Application that reads this file.
  APPLICATION: data-agent-prod

jobs:
  publish:
    # Only on the company GitHub. A copy of this repo on github.com has no
    # build machines, so there the job is skipped.
    if: github.server_url != 'https://github.com'
    # The build machines of the company, the same ones the defect agent uses.
    runs-on: [code-linux, code-xlarge]
    timeout-minutes: 45
    steps:
      - name: Check the keys
        env:
          DOCKER_USERNAME: ${{ secrets.DOCKER_USERNAME }}
          DOCKER_PASSWORD: ${{ secrets.DOCKER_PASSWORD }}
          GITOPS_REPO_TOKEN: ${{ secrets.GITOPS_REPO_TOKEN }}
        run: |
          set -euo pipefail
          missing=0
          for key in DOCKER_USERNAME DOCKER_PASSWORD GITOPS_REPO_TOKEN; do
            if [ -z "${!key}" ]; then
              echo "::error::The secret $key is missing in this repo (guide, Part E)"
              missing=1
            fi
          done
          exit "$missing"

      - name: Get the code
        uses: actions/checkout@v4
        with:
          path: ${{ env.CODE_DIR }}

      - name: Name the image
        id: tag
        run: |
          set -euo pipefail
          # The date in Korea, then the commit. The same form as the tags made by hand.
          TAG="$(TZ=Asia/Seoul date +%Y.%m.%d)-$(git -C "$CODE_DIR" rev-parse --short=7 HEAD)"
          echo "tag=$TAG" >> "$GITHUB_OUTPUT"
          echo "Image: $IMAGE:$TAG"

      - name: Set up the builder
        uses: code-actions/docker-setup-buildx-action@v3
        with:
          name: data-agent-mongodb-mcp-${{ github.run_id }}
          driver: docker-container
          use: true

      - name: Log in to the registry
        uses: code-actions/docker-login-action@v1
        with:
          registry: ${{ env.REGISTRY }}
          username: ${{ secrets.DOCKER_USERNAME }}
          password: ${{ secrets.DOCKER_PASSWORD }}

      # A tag is never used for other content. If this commit was built today
      # already, the image in the registry is kept and only the tag is written.
      - name: Look whether the registry has this tag already
        id: registry
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          if docker buildx imagetools inspect "$IMAGE:$TAG" > /dev/null 2>&1; then
            echo "found=true" >> "$GITHUB_OUTPUT"
            echo "$IMAGE:$TAG is in the registry already. It is not built again."
          else
            echo "found=false" >> "$GITHUB_OUTPUT"
            echo "$IMAGE:$TAG is not in the registry yet. It is built now."
          fi

      # The same build folder as in Part A of the deploy guide: the code in a
      # folder of its own, a config.yaml of one line beside it, and a list of
      # things that stay out of the image.
      - name: Prepare the build folder
        if: steps.registry.outputs.found != 'true'
        run: |
          set -euo pipefail
          if [ ! -f "$CODE_DIR/Dockerfile" ]; then
            echo "::error::This repo has no Dockerfile in its top folder (guide, Check 12)"
            exit 1
          fi
          echo "server_port: $SERVER_PORT" > config.yaml
          cat > .dockerignore <<'EOF'
          **/.git
          **/.github
          **/__pycache__
          **/logs
          **/tests
          **/docs
          */temp
          */deploy
          */config.yaml
          */DEPLOY*
          */ARGOCD*
          */defect-studio-backend-service
          */defect-studio-train-service
          */mvp-vision-ai-platform
          */argocd-application-repository
          EOF

      - name: Build the image
        if: steps.registry.outputs.found != 'true'
        uses: code-actions/docker-build-push-action@v5
        with:
          context: .
          file: ${{ env.CODE_DIR }}/Dockerfile
          # Keep the image on the build machine for now. It is pushed two steps later.
          load: true
          push: false
          tags: ${{ env.IMAGE }}:${{ steps.tag.outputs.tag }}

      # Before the image leaves the build machine: it must hold the one-line
      # config.yaml and nothing from the exclude list. The content of the file
      # is never printed, in case it is the wrong one.
      - name: Look into the image
        if: steps.registry.outputs.found != 'true'
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          set -euo pipefail
          inside="$(docker run --rm "$IMAGE:$TAG" cat config.yaml)"
          if [ "$inside" != "server_port: $SERVER_PORT" ]; then
            echo "::error::The config.yaml inside the image is not the one-line file. The image is not pushed."
            exit 1
          fi
          if docker run --rm "$IMAGE:$TAG" test -e tests; then
            echo "::error::The folder tests is inside the image, so the exclude list was not used. The image is not pushed."
            exit 1
          fi
          echo "config.yaml has its one line, and the exclude list was used."

      - name: Push the image
        if: steps.registry.outputs.found != 'true'
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          set -euo pipefail
          docker push "$IMAGE:$TAG"

      - name: Write the tag into the production settings
        env:
          TAG: ${{ steps.tag.outputs.tag }}
          # The branch this run builds. It goes into the commit message and the summary.
          BRANCH: ${{ github.ref_name }}
          GITOPS_REPO_TOKEN: ${{ secrets.GITOPS_REPO_TOKEN }}
        run: |
          set -euo pipefail
          work="$RUNNER_TEMP/deploy-repo"
          rm -rf "$work"
          git clone --quiet --branch "$DEPLOY_BRANCH" \
            "https://x-access-token:${GITOPS_REPO_TOKEN}@github.sec.samsung.net/${DEPLOY_REPO}.git" "$work"
          cd "$work"
          if [ ! -f deploy/ci/set_image_tag.py ]; then
            echo "::error::deploy/ci/set_image_tag.py is not on branch $DEPLOY_BRANCH of $DEPLOY_REPO (guide, F1)"
            exit 1
          fi
          git config user.name "data-agent-ci"
          git config user.email "data-agent-ci@noreply.sec.samsung.net"
          # Another workflow may write into the same file at the same moment.
          # Then the push is refused, and this loop starts again from the newest state.
          for attempt in 1 2 3 4 5; do
            git fetch --quiet origin "$DEPLOY_BRANCH"
            git reset --quiet --hard "origin/$DEPLOY_BRANCH"
            python3 deploy/ci/set_image_tag.py set "$VALUES_FILE" "$PROGRAM" "$TAG" | tee "$RUNNER_TEMP/change.txt"
            if git diff --quiet; then
              echo "The settings file has this tag already. Nothing to commit."
              break
            fi
            # "[skip ci]" tells GitHub not to start any workflow for this commit.
            git commit --quiet --all --message "[deploy] production $PROGRAM image $TAG from branch ${BRANCH:-unknown} [skip ci]"
            if git push --quiet origin "HEAD:$DEPLOY_BRANCH"; then
              echo "Committed to $DEPLOY_BRANCH: $(git rev-parse --short=7 HEAD)"
              break
            fi
            if [ "$attempt" = 5 ]; then
              echo "::error::Could not push to $DEPLOY_BRANCH of $DEPLOY_REPO after 5 tries"
              exit 1
            fi
            sleep 3
          done
          {
            echo "### Production settings file"
            echo
            echo "Branch: \`${BRANCH:-unknown}\`"
            echo
            echo "Image: \`$IMAGE:$TAG\`"
            echo
            echo '```'
            cat "$RUNNER_TEMP/change.txt"
            echo '```'
            echo
            echo "Nothing has changed in the cluster yet. Next: Argo CD, $APPLICATION, REFRESH, DIFF, SYNC."
          } >> "$GITHUB_STEP_SUMMARY"

      - name: Tidy up the build machine
        if: always()
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          rm -rf "$RUNNER_TEMP/deploy-repo"
          if [ -n "$TAG" ]; then
            docker rmi "$IMAGE:$TAG" > /dev/null 2>&1 || true
          fi
````

### `deploy/github-actions/milvus-mcp/publish.yaml`

Goes into the repo of the Milvus MCP server as `.github/workflows/publish.yaml` (G3).

````yaml
# Publish: builds the Milvus MCP server image, pushes it to the registry, and writes
# the new tag into the production settings file of the data agent.
#
# This file belongs into the repo of the Milvus MCP server on the company GitHub, as
#   .github/workflows/publish.yaml
# Guide: docs/data-agent-github-actions-2026-12-07.md
#
# It never starts by itself. It has a button: "Actions", "Publish",
# "Run workflow". The box of the button asks which branch to build.
# It changes one file in Git and nothing in the cluster. Production changes
# when you press SYNC on data-agent-prod in Argo CD afterwards.

name: Publish

on:
  workflow_dispatch:

permissions:
  contents: read

# Two runs of this workflow never work at the same time. The second one waits.
concurrency:
  group: data-agent-publish-milvus-mcp
  cancel-in-progress: false

env:
  REGISTRY: dice-docker-local.bart.sec.samsung.net
  IMAGE: dice-docker-local.bart.sec.samsung.net/cosmo-milvus-mcp-server
  # The folder name the Dockerfile expects (COPY ./cosmo-milvus-mcp-server ...).
  CODE_DIR: cosmo-milvus-mcp-server
  # The one line of the config.yaml inside the image.
  SERVER_PORT: "10422"
  # The block of the settings file that gets the tag.
  PROGRAM: milvusMcp
  # Where the settings files are: the backend repo, branch master.
  DEPLOY_REPO: GT8-AutomationVision/cosmo-data-agent-backend
  DEPLOY_BRANCH: master
  VALUES_FILE: deploy/argocd/environments/production/data-agent.yaml
  # The Argo CD Application that reads this file.
  APPLICATION: data-agent-prod

jobs:
  publish:
    # Only on the company GitHub. A copy of this repo on github.com has no
    # build machines, so there the job is skipped.
    if: github.server_url != 'https://github.com'
    # The build machines of the company, the same ones the defect agent uses.
    runs-on: [code-linux, code-xlarge]
    timeout-minutes: 45
    steps:
      - name: Check the keys
        env:
          DOCKER_USERNAME: ${{ secrets.DOCKER_USERNAME }}
          DOCKER_PASSWORD: ${{ secrets.DOCKER_PASSWORD }}
          GITOPS_REPO_TOKEN: ${{ secrets.GITOPS_REPO_TOKEN }}
        run: |
          set -euo pipefail
          missing=0
          for key in DOCKER_USERNAME DOCKER_PASSWORD GITOPS_REPO_TOKEN; do
            if [ -z "${!key}" ]; then
              echo "::error::The secret $key is missing in this repo (guide, Part E)"
              missing=1
            fi
          done
          exit "$missing"

      - name: Get the code
        uses: actions/checkout@v4
        with:
          path: ${{ env.CODE_DIR }}

      - name: Name the image
        id: tag
        run: |
          set -euo pipefail
          # The date in Korea, then the commit. The same form as the tags made by hand.
          TAG="$(TZ=Asia/Seoul date +%Y.%m.%d)-$(git -C "$CODE_DIR" rev-parse --short=7 HEAD)"
          echo "tag=$TAG" >> "$GITHUB_OUTPUT"
          echo "Image: $IMAGE:$TAG"

      - name: Set up the builder
        uses: code-actions/docker-setup-buildx-action@v3
        with:
          name: data-agent-milvus-mcp-${{ github.run_id }}
          driver: docker-container
          use: true

      - name: Log in to the registry
        uses: code-actions/docker-login-action@v1
        with:
          registry: ${{ env.REGISTRY }}
          username: ${{ secrets.DOCKER_USERNAME }}
          password: ${{ secrets.DOCKER_PASSWORD }}

      # A tag is never used for other content. If this commit was built today
      # already, the image in the registry is kept and only the tag is written.
      - name: Look whether the registry has this tag already
        id: registry
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          if docker buildx imagetools inspect "$IMAGE:$TAG" > /dev/null 2>&1; then
            echo "found=true" >> "$GITHUB_OUTPUT"
            echo "$IMAGE:$TAG is in the registry already. It is not built again."
          else
            echo "found=false" >> "$GITHUB_OUTPUT"
            echo "$IMAGE:$TAG is not in the registry yet. It is built now."
          fi

      # The same build folder as in Part A of the deploy guide: the code in a
      # folder of its own, a config.yaml of one line beside it, and a list of
      # things that stay out of the image.
      - name: Prepare the build folder
        if: steps.registry.outputs.found != 'true'
        run: |
          set -euo pipefail
          if [ ! -f "$CODE_DIR/Dockerfile" ]; then
            echo "::error::This repo has no Dockerfile in its top folder (guide, Check 12)"
            exit 1
          fi
          echo "server_port: $SERVER_PORT" > config.yaml
          cat > .dockerignore <<'EOF'
          **/.git
          **/.github
          **/__pycache__
          **/logs
          **/tests
          **/docs
          */temp
          */deploy
          */config.yaml
          */DEPLOY*
          */ARGOCD*
          */defect-studio-backend-service
          */defect-studio-train-service
          */mvp-vision-ai-platform
          */argocd-application-repository
          EOF

      - name: Build the image
        if: steps.registry.outputs.found != 'true'
        uses: code-actions/docker-build-push-action@v5
        with:
          context: .
          file: ${{ env.CODE_DIR }}/Dockerfile
          # Keep the image on the build machine for now. It is pushed two steps later.
          load: true
          push: false
          tags: ${{ env.IMAGE }}:${{ steps.tag.outputs.tag }}

      # Before the image leaves the build machine: it must hold the one-line
      # config.yaml and nothing from the exclude list. The content of the file
      # is never printed, in case it is the wrong one.
      - name: Look into the image
        if: steps.registry.outputs.found != 'true'
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          set -euo pipefail
          inside="$(docker run --rm "$IMAGE:$TAG" cat config.yaml)"
          if [ "$inside" != "server_port: $SERVER_PORT" ]; then
            echo "::error::The config.yaml inside the image is not the one-line file. The image is not pushed."
            exit 1
          fi
          if docker run --rm "$IMAGE:$TAG" test -e tests; then
            echo "::error::The folder tests is inside the image, so the exclude list was not used. The image is not pushed."
            exit 1
          fi
          echo "config.yaml has its one line, and the exclude list was used."

      - name: Push the image
        if: steps.registry.outputs.found != 'true'
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          set -euo pipefail
          docker push "$IMAGE:$TAG"

      - name: Write the tag into the production settings
        env:
          TAG: ${{ steps.tag.outputs.tag }}
          # The branch this run builds. It goes into the commit message and the summary.
          BRANCH: ${{ github.ref_name }}
          GITOPS_REPO_TOKEN: ${{ secrets.GITOPS_REPO_TOKEN }}
        run: |
          set -euo pipefail
          work="$RUNNER_TEMP/deploy-repo"
          rm -rf "$work"
          git clone --quiet --branch "$DEPLOY_BRANCH" \
            "https://x-access-token:${GITOPS_REPO_TOKEN}@github.sec.samsung.net/${DEPLOY_REPO}.git" "$work"
          cd "$work"
          if [ ! -f deploy/ci/set_image_tag.py ]; then
            echo "::error::deploy/ci/set_image_tag.py is not on branch $DEPLOY_BRANCH of $DEPLOY_REPO (guide, F1)"
            exit 1
          fi
          git config user.name "data-agent-ci"
          git config user.email "data-agent-ci@noreply.sec.samsung.net"
          # Another workflow may write into the same file at the same moment.
          # Then the push is refused, and this loop starts again from the newest state.
          for attempt in 1 2 3 4 5; do
            git fetch --quiet origin "$DEPLOY_BRANCH"
            git reset --quiet --hard "origin/$DEPLOY_BRANCH"
            python3 deploy/ci/set_image_tag.py set "$VALUES_FILE" "$PROGRAM" "$TAG" | tee "$RUNNER_TEMP/change.txt"
            if git diff --quiet; then
              echo "The settings file has this tag already. Nothing to commit."
              break
            fi
            # "[skip ci]" tells GitHub not to start any workflow for this commit.
            git commit --quiet --all --message "[deploy] production $PROGRAM image $TAG from branch ${BRANCH:-unknown} [skip ci]"
            if git push --quiet origin "HEAD:$DEPLOY_BRANCH"; then
              echo "Committed to $DEPLOY_BRANCH: $(git rev-parse --short=7 HEAD)"
              break
            fi
            if [ "$attempt" = 5 ]; then
              echo "::error::Could not push to $DEPLOY_BRANCH of $DEPLOY_REPO after 5 tries"
              exit 1
            fi
            sleep 3
          done
          {
            echo "### Production settings file"
            echo
            echo "Branch: \`${BRANCH:-unknown}\`"
            echo
            echo "Image: \`$IMAGE:$TAG\`"
            echo
            echo '```'
            cat "$RUNNER_TEMP/change.txt"
            echo '```'
            echo
            echo "Nothing has changed in the cluster yet. Next: Argo CD, $APPLICATION, REFRESH, DIFF, SYNC."
          } >> "$GITHUB_STEP_SUMMARY"

      - name: Tidy up the build machine
        if: always()
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          rm -rf "$RUNNER_TEMP/deploy-repo"
          if [ -n "$TAG" ]; then
            docker rmi "$IMAGE:$TAG" > /dev/null 2>&1 || true
          fi
````
