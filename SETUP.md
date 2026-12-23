# Setup (works from a phone browser, use "Desktop site")

Never paste keys or passwords into a chat. They go only into GitHub Secrets.

## 1. GitHub
1. Sign up at github.com and create a new **public** repository (secrets stay hidden). Tick "Add a README".
2. Add file > Create new file. Name it `main.py`, paste the code, commit.
3. Add file > Create new file. Name it `.github/workflows/daily.yml` (type the slashes), paste, commit.

## 2. Gemini key (free)
At aistudio.google.com tap "Get API key" and create one. Do not add billing.

## 3. YouTube permission
1. At console.cloud.google.com create a project.
2. APIs & Services > Library > enable **YouTube Data API v3**.
3. Google Auth Platform: fill in app name and email, audience **External**, then **Publish app** (status "In production"). In "Testing", the token dies after 7 days.
4. Clients > Create client > **Web application**. Add redirect URI `https://developers.google.com/oauthplayground`. Copy the Client ID and Client secret.
5. Open developers.google.com/oauthplayground. Gear icon > "Use your own OAuth credentials" > paste both.
6. In the scope box enter `https://www.googleapis.com/auth/youtube.upload`, tap Authorize APIs, choose your channel. On the "unverified app" screen: Advanced > continue (it is your own app).
7. Tap "Exchange authorization code for tokens" and copy the **refresh token**.

## 4. Secrets
Repository > Settings > Secrets and variables > Actions > New repository secret:
`GEMINI_API_KEY`, `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`

## 5. Run
Actions tab > Daily Short > Run workflow. The video appears in YouTube Studio as **private**.

After you have checked a few videos: Settings > Secrets and variables > Actions > **Variables** > add `PRIVACY` = `public`.
It then posts publicly every day at about 7 PM IST (GitHub can run late).
If YouTube still forces a video to private, your Google project needs YouTube's free API audit.

## Change things
Add these under `env:` in daily.yml: `NICHE` (topic area), `VOICE` (e.g. en-US-AvaNeural), `GEMINI_MODEL`.
