# Social Downloader

## Chalane ka tareeqa (GitHub Codespaces)
1. Code → Codespaces → Create codespace on main
2. Terminal mein: `bash start.sh`
3. Jo APP LINK aur ACCESS KEY dikhe, phone ke browser mein istemal karein.

Terminal band ya codespace stop hone par app band ho jati hai.

## Apne server par (Docker)
    cd server
    docker build -t social-downloader .
    docker run -p 8000:8000 -e API_KEY=lambi-random-key social-downloader

Public release se pehle HTTPS, user login aur rate limit zaroori hain.

## Mobile app (ikhtiyari)
`app/` folder mein Expo (SDK 58) app hai. `app/.env.example` ko `.env` banayein, phir `npm install` aur `npx expo start`.

Sirf apni ya ijazat wali videos download karein.
