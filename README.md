# Reel auto-poster

Posts the next reel in `queue.json` to Instagram each time you run the workflow, with its caption, cover frame, AI label and first comment. GitHub runs it for free, so your laptop can stay off.

## Set up once

1. **Instagram:** switch to a professional account (Creator or Business). Settings > Account type and tools.
2. **GitHub:** create a **public** repository named `insta-autopost` and push this folder to it. Public matters, because Instagram downloads each video from a public link. Anyone who finds the repo can see reels that are not posted yet.
3. **Host the videos:** in the repo, Settings > Pages > Deploy from a branch > `main` > `/ (root)`.
4. **Instagram token (Facebook Login, needs a Facebook Page):**
   - Create a Facebook Page and link your Instagram account to it.
   - At developers.facebook.com, create an app with the use case "Manage messaging and content on Instagram" and open API setup with Facebook login.
   - Open the Graph API Explorer, pick your app and "User Token", and add `instagram_basic`, `instagram_content_publish`, `instagram_manage_comments`, `pages_show_list`, `pages_read_engagement` and `business_management`. Press Generate Access Token and select your Page and Instagram account.
   - Paste the token in the Access Token Debugger, press Debug, then Extend Access Token. This one lasts about 60 days.
   - Optional, for a token with no expiry date: put the extended token in the Explorer, run `me/accounts?fields=name,access_token`, and use the Page's `access_token` instead.
   Tokens from Instagram Login and Unified Login also work. If the check says no account was found, save the Instagram account ID as the secret `IG_USER_ID`.
5. **Store it as a secret:** repo Settings > Secrets and variables > Actions > New secret, name `IG_TOKEN`. Never put the token in a file or a chat.
6. **Keep the token alive:** replace `IG_TOKEN` by hand before its 60 days run out, or use the Page token above. (The refresh workflow only renews Instagram Login tokens, and needs a GitHub token saved as `GH_PAT`.)
7. **Test:** Actions > Post next reel > Run workflow. Leave "Check only" ticked first. Untick it to publish one reel for real.

## Everyday use

- **Add reels:** put the videos in `reels/`, add entries to `queue.json`, and push. Top of the list goes first.
- **Pin the first comment:** Instagram's API cannot pin, so hold the comment in the app and tap Pin.
- **Hold one back:** add `"paused": true` to its entry.
- **Stop everything:** Actions > Post next reel > Disable workflow.
- **Cut a new video:** `python tools/make_reels.py song.mp4 cuts.json`

Keep `"ai_label": true` on songs with AI-generated vocals. Captions with more than 5 hashtags are refused before they reach Instagram.

## YouTube Shorts

Run Actions > Post next Short. It posts the next Short in `shorts.json` and logs it in `posted_shorts.json`. It only runs by hand.

1. **Google Cloud Console:** create a project and enable YouTube Data API v3.
2. **OAuth consent screen:** External, then publish it to "In production". In Testing, the login expires after 7 days.
3. **OAuth client:** type Web application, redirect URI `https://developers.google.com/oauthplayground`.
4. **OAuth Playground:** in the gear menu use your own credentials, authorise `https://www.googleapis.com/auth/youtube.force-ssl` with the channel's Google account, then exchange the code for tokens.
5. **GitHub secrets:** `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`. Never put them in a file or a chat.
6. **By hand in YouTube:** pin the first comment and set the Related video to the full song.

## Instagram stories

Run Actions > Post next story. The videos are in `stories/`, listed in `stories.json`, and logged in `posted_stories.json`. It only runs by hand.

- **Turns:** it takes the song that has waited longest, or the one you choose. The same story waits 24 hours before it can go up again.
- **Check only** sends the video to Instagram for processing but publishes nothing.
- **Link:** Instagram's API cannot add a link sticker, so the stories say "Link in bio".
- **New song:** add the video and a `stories.json` entry, and add its id to the options in `.github/workflows/post-story.yml`.
