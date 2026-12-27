# Reel auto-poster

Posts the next reel in `queue.json` to Instagram every day at about 7:17 PM India time, with its caption, cover frame, AI label and first comment. GitHub runs it for free, so your laptop can stay off.

## Set up once

1. **Instagram:** switch to a professional account (Creator or Business). Settings > Account type and tools.
2. **GitHub:** create a **public** repository named `insta-autopost` and push this folder to it. Public matters, because Instagram downloads each video from a public link. Anyone who finds the repo can see reels that are not posted yet.
3. **Host the videos:** in the repo, Settings > Pages > Deploy from a branch > `main` > `/ (root)`.
4. **Instagram token:** at developers.facebook.com create an app and add Instagram. Open Instagram > API setup with Instagram business login, add your account, and press Generate token. The app needs `instagram_business_basic`, `instagram_business_content_publish` and `instagram_business_manage_comments` (for the first comment).
5. **Store it as a secret:** repo Settings > Secrets and variables > Actions > New secret, name `IG_TOKEN`. Never put the token in a file or a chat.
6. **Keep the token alive:** create a fine-grained GitHub token for this repo with Secrets: read and write, and save it as the secret `GH_PAT`. Without it, replace `IG_TOKEN` by hand before its 60 days run out.
7. **Test:** Actions > Post next reel > Run workflow. Leave "Check only" ticked first. Untick it to publish one reel for real.

## Everyday use

- **Add reels:** put the videos in `reels/`, add entries to `queue.json`, and push. Top of the list goes first.
- **Pin the first comment:** Instagram's API cannot pin, so hold the comment in the app and tap Pin.
- **Hold one back:** add `"paused": true` to its entry.
- **Stop everything:** Actions > Post next reel > Disable workflow.
- **Change the time:** edit `cron` in `.github/workflows/post.yml`. It is in UTC, so subtract 5:30 from India time. GitHub can start late when it is busy.
- **Cut a new video:** `python tools/make_reels.py song.mp4 cuts.json`

Keep `"ai_label": true` on songs with AI-generated vocals. Captions with more than 5 hashtags are refused before they reach Instagram.
