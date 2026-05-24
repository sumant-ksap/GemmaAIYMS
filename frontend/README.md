# Gemma AI Frontend

This React application provides a professional UI for the Gemma AI project.

## Setup

1. Change into the frontend folder:

```powershell
cd frontend
```

2. Install dependencies:

```powershell
npm install
```

3. Start the development server:

```powershell
npm run dev
```

## Features

- Trailer ID input
- Yard scan question field
- Fitness audit request to `http://localhost:8001/v1/truck/full-fitness-report`
- Yard scan request to `http://localhost:8000/v1/yard/full-scan-report`
- Popup chatbot for `http://localhost:8000/v1/chat`
- Responsive card-based results layout

## Notes

- Ensure backend servers are running and CORS is enabled.
- Update `src/App.tsx` if your backend ports or endpoints differ.
