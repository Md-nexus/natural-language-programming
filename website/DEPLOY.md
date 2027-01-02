# Putting the website on Cloudflare Pages

One Pages project serves both the website and the playground (at `/playground/`).

The live project is `highnative` (https://highnative.pages.dev). It is not connected to the repository, so a push does not update it: deploy from your computer.

## Deploy

```sh
pip install -r requirements.txt markdown
python3 website/make_site.py --address https://<project>.pages.dev
npx wrangler login
npx wrangler pages project create <project> --production-branch main
npx wrangler pages deploy website/dist --project-name <project> --branch main
```

## Check it

Open the home page, the download page and `/playground/`, then run a program in the playground. 