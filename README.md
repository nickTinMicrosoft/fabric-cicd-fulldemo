# Microsoft Fabric CI/CD — Full Demo (GitHub + fabric-cicd)

An end-to-end, **customer-replicable** demo of a Microsoft Fabric CI/CD lifecycle
driven by **GitHub**:

1. Change a **Notebook** in a **Dev** Fabric workspace
2. **Commit + push** to GitHub (Fabric native Git integration)
3. **Deploy** Git → **Production** workspace via `fabric-cicd` + **GitHub Actions**
4. **Roll back** Production (`git revert` → redeploy) and see the old notebook return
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
- **Rollback** — `git revert` the commit, the Action redeploys, and
  `unpublish_all_orphan_items` removes anything deleted in the revert (a *true*
  rollback, not just an overwrite).

---

## Repository contents

```
fabric_cicd_fulldemo/
├─ README.md                         # this runbook
├─ requirements.txt                  # fabric-cicd, azure-identity
├─ deploy.py                         # publishes workspace/ to Prod (SPN auth)
├─ parameter.yml                     # env-specific value replacement (placeholder)
├─ .gitignore
├─ .github/workflows/deploy.yml      # push-to-main + manual deploy to Prod
└─ workspace/                        # Fabric Git folder (source of truth)
   └─ nb_demo.Notebook/
      ├─ notebook-content.py         # prints "VERSION 1"
      └─ .platform                   # Fabric item metadata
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

1. **Show Dev** — open `nb_demo` in `Demo-Dev` (prints `VERSION 1`).
2. **Change in Dev** — edit to `VERSION 2`. In **Source control**, **Commit** →
   push to GitHub.
3. **Deploy to Prod** — the push to `main` auto-triggers the Action (or **Run
   workflow** manually). Show the logs → open `Demo-Prod` → `nb_demo` now prints
   `VERSION 2`.
4. **Roll back Prod** — in GitHub, revert the commit:
   ```bash
   git revert HEAD --no-edit
   git push
   ```
   The revert push re-triggers the Action → Prod redeploys the prior state.
5. **Verify rollback** — open `nb_demo` in `Demo-Prod` → **`VERSION 1` is back**.
6. **Fix again in Dev** — edit to `VERSION 3`, commit/push from Dev → Action
   deploys → `Demo-Prod` shows `VERSION 3`.
7. **(Extensibility)** — add a Data Pipeline or Lakehouse in Dev and commit. The
   same Action deploys it and can roll it back with **no code change** (those
   types are already in `item_type_in_scope`).

---

## Rollback mechanics

| Method | Command | When to use |
|---|---|---|
| **Revert (recommended)** | `git revert <sha> && git push` | Clean history, safe on shared repos. Primary demo path. |
| Reset + force-push | `git reset --hard <sha> && git push --force` | Simpler diff, but rewrites history — solo repos only. |
| Manual dispatch on old ref | Actions → Run workflow → pick a previous commit | Redeploy a known-good commit without changing `main`. |

`deploy.py` calls `unpublish_all_orphan_items`, so items **removed** by a revert
are also removed from Prod — a true rollback, not just an overwrite.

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
