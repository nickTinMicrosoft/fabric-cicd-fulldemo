# Microsoft Fabric CI/CD — Full Demo (GitHub + fabric-cicd)

An end-to-end, **customer-replicable** demo of a Microsoft Fabric CI/CD lifecycle
driven by **GitHub**:

1. Change a **Notebook** in a **Dev** Fabric workspace
2. **Commit + push** to GitHub (Fabric native Git integration)
3. **Deploy** Git → **Production** workspace via `fabric-cicd` + **GitHub Actions**
4. **Roll back** Production (one-click **Rollback** Action → redeploy) and see the old notebook return
5. **"Fix"** in Dev again and redeploy the new version

> **Source of truth is Git.** Prod is a *deployment target* only — it is written
> to exclusively by the GitHub Action. Rollback is just reverting a commit.

---

## Architecture

```
  Dev Fabric Workspace  --(Fabric Git integration: commit/push)-->  GitHub repo (main)
                                                                          |
                                                    GitHub Actions (fabric-cicd, SPN auth)
                                                                          |
                                                                          v
                                                        Prod Fabric Workspace (deploy target)
```

- **Dev workspace** — Git-connected (two-way sync with GitHub).
- **Prod workspace** — NOT git-connected; only the Action writes to it.
- **Rollback** — a one-click **Rollback Production** Action reverts the commit on
  `main` and redeploys; `unpublish_all_orphan_items` removes anything deleted in
  the revert (a *true* rollback, not just an overwrite). No local clone required —
  the whole flow lives in Fabric + the GitHub website.

---

## Repository contents

```
fabric_cicd_fulldemo/
├─ README.md                         # this runbook
├─ requirements.txt                  # fabric-cicd, azure-identity
├─ deploy.py                         # publishes workspace/ to Prod (SPN auth)
├─ parameter.yml                     # environment-agnostic binding rules (name-based)
├─ .gitignore
├─ .github/workflows/deploy.yml      # push-to-main + manual deploy to Prod
├─ .github/workflows/rollback.yml    # one-click Rollback Production (revert + redeploy)
└─ workspace/                        # Fabric Git folder (source of truth)
   ├─ nb_demo.Notebook/              # prints VERSION; attach to lh_CICDDemo to demo rebinding
   ├─ lh_CICDDemo.Lakehouse/         # demo lakehouse (co-deployed)
   └─ Pipeline_cicd.DataPipeline/    # runs nb_demo (referenced by logicalId -> auto-remapped)
```

---

## Prerequisites

| Requirement | Notes |
|---|---|
| Fabric capacity | Trial, F-SKU, or Premium P-SKU. |
| Entra app registration rights | To create the service principal, or ask an admin. |
| Tenant setting: **Service principals can use Fabric APIs** | Enable for the SPN's security group (Fabric Admin portal → Tenant settings → Developer settings). |
| Tenant setting: **Users can synchronize workspace items with Git repositories (GitHub)** | Enables Fabric ↔ GitHub Git integration. |
| GitHub account/org | Rights to create a repo, secrets/variables, and run Actions. |
| Local tooling (optional) | Python 3.10+, `git`, VS Code for authoring. |

---

## One-time setup

### Phase A — Fabric capacity
1. Provision or assign a Fabric capacity (Trial or F2+).
2. Note the capacity name — you'll assign both workspaces to it.

### Phase B — Create Dev + Prod workspaces
1. Create workspace **`Demo-Dev`**; assign the capacity.
2. Create workspace **`Demo-Prod`**; assign the capacity.
3. Record each **Workspace ID** — it's the GUID in the URL:
   `https://app.fabric.microsoft.com/groups/<workspace-id>/...`

### Phase C — Service principal + permissions
1. Entra ID → **App registrations → New registration** (e.g. `sp-fabric-cicd-demo`).
2. **Certificates & secrets → New client secret**. Copy the secret **value now**.
3. Record: **Tenant ID**, **Client ID (Application ID)**, **Client secret**.
4. Add the SPN to the security group allowed to use Fabric APIs (per the tenant
   setting in Prerequisites).
5. Grant the SPN **Admin** (or Member) on **both** `Demo-Dev` and **`Demo-Prod`**
   (Prod is mandatory — it is the deploy target). Workspace → **Manage access →
   Add people or groups** → add the app → Admin.

### Phase D — GitHub repo + secrets/variables
1. Create a GitHub repo (e.g. `fabric-cicd-fulldemo`), default branch **`main`**.
2. Push this folder's contents to it (see *Publishing this code* below).
3. Repo → **Settings → Secrets and variables → Actions**:
   - **Secrets**: `AZURE_TENANT_ID`, `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET`
   - **Variables**: `PROD_WORKSPACE_ID` = the `Demo-Prod` workspace GUID

### Phase E — Connect the Dev workspace to GitHub
1. `Demo-Dev` → **Workspace settings → Git integration → GitHub**.
2. Connect to your repo, branch **`main`**, **Git folder = `/workspace`**.
   > This must match `REPOSITORY_DIRECTORY = "workspace"` in `deploy.py`.
3. **Sync** so the workspace and repo agree. If you pushed the sample
   `nb_demo` first, it appears in `Demo-Dev`; otherwise create it in Phase F.

### Phase F — Author the sample Notebook in Dev
1. In `Demo-Dev`, open **`nb_demo`** (synced from the repo) or create it.
2. Confirm it prints **`VERSION 1`**.
3. If created new: **Source control** panel → **Commit** → push to GitHub.
   Fabric serializes it into `workspace/nb_demo.Notebook/`.

### Phase G — Verify the deployment path
1. Repo → **Actions → Deploy to Fabric Production → Run workflow** (manual).
2. Watch it install `fabric-cicd` and run `deploy.py`.
3. Open `Demo-Prod` → `nb_demo` should be present, printing `VERSION 1`.

You are now ready to demo. ✅

---

## Live demo runbook (talk-track)

The **same** `deploy.yml` drives both acts. There is **no "flip"** — the branch
you commit to decides the path. `push → main` deploys; `pull_request → main`
runs a dry-run gate; merging a PR is a push to `main`, so it deploys.

### Tonight-prep (do NOT do these live)
1. **Confirm dual-trigger workflow** is on `main` (this repo's `deploy.yml`).
2. **Create the `dev` branch** *after* any Act 1 changes so it starts in sync:
   ```bash
   git checkout main && git pull
   git checkout -b dev && git push -u origin dev
   ```
3. **(For Act 2) Reconnect the Dev workspace to `dev`** — Fabric portal →
   `Demo-Dev` → Workspace settings → Git integration → disconnect from `main`,
   reconnect to the **`dev`** branch, folder `/workspace`, then **Update all** to
   sync. Verify `nb_demo` shows. *(Fabric commits push to whatever branch the
   workspace is connected to — so it must be `dev`, not the protected `main`.)*
4. **(Optional, to enforce PR-only) Branch protection on `main`** — repo →
   Settings → Branches → add rule for `main` → **Require a pull request before
   merging**, and check **Do not allow bypassing the above settings** so an admin
   can't accidentally push straight to `main` and undercut the story.

### Act 1 — Direct commit to `main` (fast, ungated)
1. **Show Dev** — open `nb_demo` in `Demo-Dev` (prints `VERSION 1`).
2. **Change in Dev** — edit to `VERSION 2`. **Source control → Commit** → pushes
   to `main`.
3. **Deploy to Prod** — the push to `main` auto-triggers the `deploy` job. Show
   the logs → open `Demo-Prod` → `nb_demo` now prints `VERSION 2`.
4. **Roll back (one click)** — repo → **Actions → Rollback Production → Run
   workflow**. Leave **sha** blank (reverts the most recent commit) and add an
   optional **reason**. The Action reverts the commit on `main` *and* redeploys
   Prod in one run — **no local clone or terminal needed** (the client is Fabric →
   GitHub only).
5. **Verify** — `Demo-Prod` → `nb_demo` shows **`VERSION 1`** again. In `Demo-Dev`
   Source control you'll see an incoming **Update** — click **Update all** to
   resync Dev.

### Act 2 — Branch + Pull Request (gated release + whole-PR rollback)
1. **Branch for the release** — work happens on `dev`, not `main`:
   ```bash
   git checkout dev && git pull
   ```
   (Or make the change in the **GitHub UI on `dev`** if you'd rather keep Fabric
   out of this act.)
2. **Change in Dev** — edit `nb_demo` to `VERSION 3`. **Commit** → pushes to
   **`dev`**. Point out: **nothing deploys** — `dev` isn't a deploy trigger.
3. **Open the PR** `dev → main`. The **`validate` job runs a dry-run** on the PR
   (auth + item discovery) — **no Prod changes**. This is the gate/review point.
4. **Merge the PR** (use **Squash and merge** so the whole release is one commit
   and is trivially revertable). The merge is a push to `main` → `deploy` runs →
   `Demo-Prod` shows **`VERSION 3`**.
5. **Roll back the release (whole PR)** — on the **merged PR page** click
   **Revert**, which opens a revert PR; merge it. That one revert redeploys the
   entire batch's prior state → `Demo-Prod` back to **`VERSION 2`**. *(Alternative,
   same result: **Actions → Rollback Production → Run workflow** and paste the
   PR's **merge commit SHA** into **sha** — the workflow auto-detects the merge
   commit and reverts it with `-m 1`.)*
6. **Resync Dev** — in `Demo-Dev` Source control, **Update all** to pull the
   revert back into the workspace.

### Extensibility
Add a Data Pipeline or Lakehouse in Dev and commit — the same Action deploys and
rolls it back with **no code change** (those types are already in
`item_type_in_scope`). For how their **cross-environment references** (a notebook's
lakehouse, a pipeline's warehouse/connection) rebind by name, see
[Environment-agnostic binding architecture](#environment-agnostic-binding-architecture).

---

## Rollback mechanics

The client's environment is **Fabric → GitHub only (no local clone)**, so every
rollback path below runs from the **GitHub website** — no terminal required.

| Method | How (all in the browser) | When to use |
|---|---|---|
| **Rollback Production button** *(primary)* | **Actions → Rollback Production → Run workflow** (blank `sha` = latest commit, or paste a specific SHA) | Any rollback — **Act 1** direct commits *and* **Act 2** merge commits (auto-detected). Reverts on `main` **and** redeploys in one run. |
| **Revert a whole PR (batch)** | Merged PR page → **Revert** → merge the revert PR | Act 2 rollback. Undoes an entire squashed/merged release in one step. |
| Manual redeploy of an old ref | **Actions → Deploy to Fabric Production → Run workflow** on a previous commit | Redeploy a known-good commit without adding a revert to history. |

> The **Rollback Production** workflow (`.github/workflows/rollback.yml`) pushes the
> revert with the built-in `GITHUB_TOKEN`. That token push does **not** re-trigger
> `deploy.yml` (GitHub blocks token pushes from starting other workflows), which is
> why the rollback workflow runs the deploy itself — one button, one deploy.
>
> If `main` has **branch protection requiring PRs**, allow `github-actions` to
> bypass it (or leave `main` unprotected for the demo), otherwise the revert push
> is rejected.

`deploy.py` calls `unpublish_all_orphan_items`, so items **removed** by a revert
are also removed from Prod — a true rollback, not just an overwrite. **Squash-merging**
each release keeps a batch = one commit, so a single revert rolls back the whole
release atomically.

---

## Environment-agnostic binding architecture

This is how I make **any** committed item deploy cleanly to another workspace —
notebook, lakehouse, pipeline, semantic model — without hand-editing GUIDs per
environment. The demo items (`nb_demo`, `lh_CICDDemo`, `Pipeline_cicd`) illustrate it.

### The core principle: resolve references by *name*, at deploy time

Every environment-specific problem in Fabric is really a **reference**: a pipeline
points at a notebook, a notebook is attached to a lakehouse, a pipeline writes to a
warehouse, a model binds to a connection. Each reference is stored as a **GUID that
is only valid in the workspace it was authored in**. So instead of committing Prod
GUIDs, I let `parameter.yml` re-resolve each reference from the item's **logical
name** in the target workspace, using fabric-cicd's dynamic variables:

| Variable | Resolves to |
|---|---|
| `$workspace.$id` | the target (e.g. Prod) workspace's ID |
| `$items.<Type>.<Name>.$id` | an item I **co-deploy from this repo**, resolved to its **new** ID in the target |
| `$workspace.<WsName>.$items.<Type>.<Name>.$id` | an item that **already lives** in another workspace (e.g. a shared Prod warehouse) |

Because the values are names, the same rules work for one item or a hundred — I'm
describing *binding rules*, not per-item GUIDs.

### One reference taxonomy → one primitive each

| Reference | Item / file | `parameter.yml` primitive | Example value |
|---|---|---|---|
| Notebook → lakehouse (`default_lakehouse`) | Notebook (`.py`) | `find_replace` | `$items.Lakehouse.lh_CICDDemo.$id` |
| Pipeline → notebook / workspace | DataPipeline (JSON) | `key_value_replace` *(or auto — see below)* | `$items.Notebook.nb_demo.$id`, `$workspace.$id` |
| Pipeline → warehouse (Prod-only) | DataPipeline (JSON) | `key_value_replace` | `$workspace.<ProdWs>.$items.Warehouse.<wh>.$id` |
| Semantic model → connection | SemanticModel | `semantic_model_binding` | `$workspace.<ProdWs>.$items.Lakehouse.lh_CICDDemo.$sqlendpointid` |
| Environment → spark pool | Environment (`Sparkcompute.yml`) | `spark_pool` | pool `name` mapped per env |

### What already auto-resolves (no rule needed)

`Pipeline_cicd` references `nb_demo` by its **logicalId** (`d4ebbf0a-…`) with
`workspaceId` `000…0` (current workspace). fabric-cicd **auto-remaps logicalId
references** to the deployed item, so that pipeline→notebook link needs **no**
`parameter.yml` entry. Rules are only for references fabric-cicd can't infer — most
notably a notebook's attached lakehouse.

### The net-new edge case (why the notebook rule exists)

When I deploy a **new notebook and a new lakehouse together**, both get created in
Prod — but fabric-cicd does **not** auto-rebind the notebook's attached lakehouse.
The Prod notebook comes up still pointing at the **Dev** lakehouse. That's expected:
a notebook's `default_lakehouse` is an environment value I own, not something the
tool guesses.

The fix: `$items.Lakehouse.lh_CICDDemo.$id` resolves to the lakehouse's ID **in the
target workspace after it's deployed** — the brand-new Prod lakehouse. So the
`find_replace` rules in `parameter.yml` (swap the Dev lakehouse ID, and the Dev
workspace ID) leave the Prod notebook attached to the **Prod** lakehouse, net-new,
with no manual step.

### Automatic vs. what I own

| Step | Automatic or owned |
|---|---|
| New lakehouse/pipeline gets created in Prod on deploy | ✅ Automatic (it's in `item_type_in_scope`) |
| Pipeline → notebook reference (by logicalId) | ✅ Automatic (fabric-cicd remaps it) |
| A notebook's attached lakehouse rebinds to Prod | ⚙️ **I own the rule once** in `parameter.yml` (by name). Then automatic on every deploy **and** rollback. |
| Dev/Prod item **names stay identical** | 🧑 Manual discipline — the naming contract that makes name resolution work. |
| If I *don't* declare a binding | 🧑 Fully manual: open the Prod item and re-point it by hand (fine one-off, doesn't scale) |

### Keep stateful Prod resources out of scope

Shared, stateful items (a warehouse holding real data, a gateway connection) should
**not** be in Git and **not** in `item_type_in_scope`. Reference them by name with
the cross-workspace variable (`$workspace.<ProdWs>.$items.Warehouse.<wh>.$id`).
Because they're out of scope, `unpublish_all_orphan_items` can never delete them, and
a rollback can never touch their data — only the items I actually committed roll back.

### How it behaves on rollback

`parameter.yml` runs on **every** deploy, including the rollback redeploy. A revert
changes item *definitions* back; the binding transform then re-applies the same
name→GUID resolution. So the whole reference graph stays consistent across deploy and
rollback, for any item type. (Just don't revert `parameter.yml` itself unless you
intend to change the bindings.)

### Turning it on for `nb_demo` → `lh_CICDDemo`

1. In Dev, attach `lh_CICDDemo` to `nb_demo` and commit. Fabric writes the Dev
   lakehouse GUID + Dev workspace GUID into `notebook-content.py`.
2. Paste those two Dev GUIDs into the `find_value` fields in `parameter.yml` (the
   `replace_value` side is already name-based). Or switch to the commented regex rule
   to avoid pasting GUIDs at all.
3. Deploy — the Prod notebook attaches to the Prod `lh_CICDDemo`, and it stays that
   way through rollbacks.

### One picture

```
Committed release (one commit):  nb_demo + lh_CICDDemo + Pipeline_cicd
        │  pipeline -> notebook (logicalId) ─► auto-remapped by fabric-cicd (no rule)
        │  notebook -> lakehouse ───────────► $items.Lakehouse.lh_CICDDemo.$id (by name)
        │  refs to the target workspace ────► $workspace.$id
        │  refs to Prod-only items ─────────► $workspace.<WsName>.$items.<Type>.<Name>.$id
        ▼
Target workspace (Dev → Prod, any target via the PROD_WORKSPACE_ID variable)
   Shared/stateful items (a Prod warehouse, connections):
      NOT in Git · NOT in scope · referenced by name only, never published/deleted
```

---

## Publishing this code to GitHub (copy-paste, with this demo's real IDs)

> Run these locally. `AZURE_CLIENT_SECRET` is in `files/sp-credentials.txt`
> (session folder) — delete that file afterward.

### 1. Create the repo and push (PowerShell, using GitHub CLI)
```powershell
cd C:\repos\fabric_cicd_fulldemo
git init
git add .
git commit -m "Fabric CI/CD full demo scaffold"
git branch -M main
gh repo create fabric-cicd-fulldemo --private --source . --remote origin --push
```
(No `gh`? Create the repo in the GitHub UI, then `git remote add origin <url>` and
`git push -u origin main`.)

### 2. Set the Action secrets + variable (values from this build)
```powershell
gh secret set AZURE_TENANT_ID     --body "17ab6ae4-62da-43e0-9140-dddeb0a17bf0"
gh secret set AZURE_CLIENT_ID     --body "f9c014b2-ec19-439c-a5d1-82a346716aad"
gh secret set AZURE_CLIENT_SECRET --body "<paste from files/sp-credentials.txt>"
gh variable set PROD_WORKSPACE_ID --body "c4f31648-1617-4047-bee2-0a383276befa"
```

### 3. Connect Demo-Dev to GitHub (Fabric portal — one-time)
- `Demo-Dev` → **Workspace settings → Git integration → GitHub**
- Repo `fabric-cicd-fulldemo`, branch **`main`**, **Git folder `/workspace`**, then **Sync**.
- Workspace ID for reference: `0afb8661-d5d1-4e9c-8a30-6c35649add0a`

### 4. Verify the deploy path
- Repo → **Actions → Deploy to Fabric Production → Run workflow**
- Open `Demo-Prod` (`c4f31648-1617-4047-bee2-0a383276befa`) → `nb_demo` prints `VERSION 1`.

> ⚠️ Prerequisite: a Fabric admin must enable **"Service principals can use Fabric
> APIs"** for group `sg-fabric-service-principals`
> (`debb1691-99c6-4994-9a24-37305ea483c4`) or step 4 fails at auth.

---

## Making a change locally (alternative to editing in Fabric)

You can also edit `workspace/nb_demo.Notebook/notebook-content.py` directly
(change the `DEMO_VERSION` string), commit, and push — the Action deploys it to
Prod, and `Demo-Dev` picks it up on its next Git **Update**.

---

## Troubleshooting

| Symptom | Likely cause / fix |
|---|---|
| Action fails at auth | SPN secret expired, or SPN not in the Fabric-API security group. |
| `403` / item not created in Prod | SPN lacks **Admin/Member** on `Demo-Prod`. |
| Notebook not detected | `Git folder` in Dev ≠ `workspace`; or `.platform` missing. |
| Nothing deploys on push | Change was outside `workspace/**` path filter, or pushed to a non-`main` branch. |
| Rollback overwrote but left extra items | Ensure `unpublish_all_orphan_items` ran (check logs). |

---

## References

- fabric-cicd docs: https://microsoft.github.io/fabric-cicd/latest/
- GitHub Action: https://github.com/marketplace/actions/deploy-microsoft-fabric-items-with-fabric-cicd
- Fabric Git integration: https://learn.microsoft.com/fabric/cicd/git-integration/intro-to-git-integration
