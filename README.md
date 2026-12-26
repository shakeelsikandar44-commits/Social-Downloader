# Social Downloader

Zaroorat: Node.js, Python 3.10+, ffmpeg, aur YouTube ke liye Deno.

## Server
    cd server
    pip install -r requirements.txt
    uvicorn main:app --host 0.0.0.0 --port 8000

## App
Pehle app/.env.example ko app/.env naam se copy karke server ka address likhein.

    cd app
    npm install
    npx expo start

Phone aur computer ek hi WiFi par hon.
Android par Expo Go gallery save rok sakta hai; us surat mein: npx expo run:android

Sirf apni ya ijazat wali videos download karein. Server ko internet par public na karein.
Agar koi platform kaam karna band kare: pip install -U "yt-dlp[default]"

## Production
    cd server
    docker build -t social-downloader .
    docker run -p 8000:8000 -e API_KEY=lambi-random-key social-downloader

- Server ko HTTPS ke peeche chalayein aur wahi https address app/.env mein dein.
- API key app ke andar hoti hai, is liye nikali ja sakti hai. Public release se pehle user login aur rate limit zaroori hain.
- APK: cd app && npx eas-cli build -p android --profile preview
