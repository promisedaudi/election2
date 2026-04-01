# Promise Voting Mobile App (Flutter)

A Flutter mobile application for student leader voting built as a companion to the existing web app.

## Setup

1. Install Flutter: https://flutter.dev/docs/get-started/install
2. Run in your project directory:

```bash
flutter pub get
flutter run
```

## Features

- Student login (simple local simulation)
- Admin login (code: `PROMISE2026`)
- Candidate cards with photo and subject combinations (PCM / PMCs / PCB)
- Candidate registration form (Admin only)
- Vote count summary
- Admin clear result endpoint integration

## Backend integration (optional)

The app uses APIs at `http://10.0.2.2:5000` for local emulator access to your Flask backend. For real device, replace with your host IP (e.g. `http://192.168.1.x:5000`).
