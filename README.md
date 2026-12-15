# CoE

The pages of the course are published at https://ndum.github.io/coe/.

Cloud of Everything (CoE) is a hands-on course on AWS for computer science students at Swiss higher vocational schools (HF) in the focus platform engineering. Its site is called *HFI - Cloud of Everything (CoE)*. The course is written in German and English.

Every student works in an account of their own in the AWS Academy Learner Lab, with a budget for the whole class. The chapters give the basics, and exercises and assignments put them into practice. A project at the end applies them to one of four given ideas or to an idea of the student's own. Networks, servers and databases are built in the console and with the AWS CLI first, from part 5 on everything is written as code with OpenTofu.

## The running case

The parts follow the case of the course CC. Wolkenwerk Bern, a fictional cooperative in Bern, runs a shared cloud for its members, among them a medical practice, a fiduciary office, a bike shop with a web shop and a small municipality. Before any member moves services to a public cloud, the platform team tries out AWS with the member portal of the cooperative.

## Repository

| Folder | Content |
|---|---|
| `site/` | the course site, built with Astro and Starlight, German at the root and English under `/en/` |
| `figures/` | the scripts that draw the figures and the favicon |
| `scripts/` | the checks of the course pages and the localization |

The applications of the case, the check scripts, the helper scripts and the templates of the hand-in repo follow in `apps/`, `checks/`, `tools/` and `templates/`.

## Working with the repo

The site and the checks need Node.js 22.18 or newer, pnpm 12 and Python 3, the CI uses Node.js 26. `corepack enable` provides the version of pnpm that `package.json` names.

```bash
pnpm install
pnpm --filter ./site run dev
pnpm --filter ./site run build
node --test "scripts/*.test.mjs"
python scripts/check_style.py
python scripts/check_parity.py
python scripts/check_links.py
```

## License

Text and figures are licensed under CC BY-SA 4.0, code under the MIT License. The license texts are in [LICENSES](LICENSES), `REUSE.toml` assigns them to the files.

AWS, AWS Academy and the names of the AWS services are trademarks of Amazon.com, Inc. or its affiliates. The course is not endorsed by Amazon Web Services.
