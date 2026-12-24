# Overleaf packages for the two papers

Two ready-to-upload Overleaf projects are provided in this folder. Each zip was extracted
into a clean folder and compiled successfully with `pdflatex` (two passes), so it compiles on
Overleaf without any local path.

| Zip | Paper | Main document | Result |
|---|---|---|---|
| `IndustryGuard_ML_Paper.zip` | ML paper (classical vs deep, `elsarticle` 5p) | `paper.tex` | 24 pages |
| `IndustryGuard_MS_SoftwareX.zip` | Microservices article (SoftwareX template) | `report.tex` | 15 pages |

Each zip contains its own `README_OVERLEAF.txt`, the `.tex` sources, included tables/appendices
and the `figs/` or `figures/` folder with every image.

## Create the two Overleaf projects (about 2 minutes)

1. Log in at <https://www.overleaf.com/login> (use the EMSI / Google account you want to own the
   projects).
2. **New Project → Upload Project**, select `IndustryGuard_ML_Paper.zip`. Repeat with
   `IndustryGuard_MS_SoftwareX.zip`.
3. For each project:
   - open **Menu** (top-left) and check **Main document**: `paper.tex` for the ML paper,
     `report.tex` for the microservices article;
   - set **Compiler** to `pdfLaTeX` (default on Overleaf);
   - click **Recompile**. You should get 24 pages and 15 pages respectively.
4. Rename the projects so the professor recognises them:
   - `IndustryGuard - ML Paper (Classical vs Deep)`
   - `IndustryGuard - Microservices Article (SoftwareX)`

## Produce the share links the professor asked for

For each project, click **Share** (top-right):

- In **Link sharing**, enable **Anyone with the link can view** (or *can edit* if the professor
  wants to comment directly), then copy the generated link. It looks like
  `https://www.overleaf.com/read/xxxxxxxxxxxx` (read-only) or a project link with a token.
- Optionally also add the professor's email address as **Reviewer** (or Editor) so the project
  appears in his Overleaf dashboard and he can leave comments.
- Send both links together, for example:

> Bonjour Professeur,
>
> Voici les liens Overleaf des deux articles :
>
> - Article Machine Learning (classique vs profond) :
>   https://www.overleaf.com/read/... (document principal : `paper.tex`, pdfLaTeX)
> - Article Microservices (template SoftwareX) :
>   https://www.overleaf.com/read/... (document principal : `report.tex`, pdfLaTeX)
>
> Les deux projets sont accessibles en lecture via les liens ; je peux vous donner les droits
> d'édition ou ajouter des remarques si besoin.
>
> Cordialement,
> Taha Ait Baissi

## If Overleaf reports an error

- **Wrong main document**: Menu → Main document → select `paper.tex` or `report.tex`.
- **Missing figure**: make sure the zip was uploaded whole (it contains `figs/` for the ML paper
  and `figures/` for the microservices article).
- **Empty project / timeout**: wait for the initial Overleaf compile to finish (large figure
  sets may take 10–20 seconds on the first build), then recompile.
- **Font or package error**: keep the compiler on `pdfLaTeX`; all packages used (`elsarticle`,
  `booktabs`, `listings`, `float`, `subcaption`, `microtype`, `hyperref`, `xcolor`) are in the
  standard TeX Live distribution installed on Overleaf.

> Note: Overleaf links must be created from your Overleaf account; the zips replace the local
> file paths so the upload is immediate and reproducible.
