# Social Downloader

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/shakeelsikandar44-commits/Social-Downloader)

YouTube, Instagram, TikTok, Snapchat (Spotlight) aur Facebook ki public videos.

## Windows
1. Python 3.10+ install karein ("Add to PATH" tick karein)
2. `start.bat` par double-click karein. Browser mein http://localhost:8000 khulega.

## Linux / Mac / GitHub Codespaces
    bash start.sh

## Docker
    cd server
    docker build -t social-downloader .
    docker run -p 8000:8000 social-downloader

Is app mein koi access key nahi: jis ke paas link ho wo isay istemal kar sakta hai.

## Mobile app (ikhtiyari)
`app/` mein Expo app hai. `app/.env.example` ko `.env` banayein, phir `npm install` aur `npx expo start`.

Video na chale to app dobara start karein (yt-dlp update ho jata hai).
Sirf apni ya ijazat wali videos download karein.
