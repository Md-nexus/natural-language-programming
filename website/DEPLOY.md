# Putting the website on Cloudflare Pages

One Pages project serves both the website and the playground (at `/playground/`).

## Settings (Cloudflare dashboard, connected to this repository)

| Setting | Value |
| --- | --- |
| Production branch | `main` |
| Framework preset | None |
| Build command | `pip install -r requirements.txt markdown && python3 website/make_site.py` |
| Build output directory | `website/dist` |
| Environment variable `HN_SITE_ADDRESS` | the site's full address, such as `https://<project>.pages.dev` |

The installers download from `HN_SITE_ADDRESS`. When you move to `https://highnative.is-a.dev`, add it under the project's custom domains, change the variable and deploy again.

## Or from your computer

```sh
pip install -r requirements.txt markdown
python3 website/make_site.py --address https://<project>.pages.dev
npx wrangler login
npx wrangler pages project create <project> --production-branch main
npx wrangler pages deploy website/dist --project-name <project> --branch main
```

## Check it

Open the home page, the download page and `/playground/`, then run a program in the playground. Add the "Try it" link to the README once that works.
