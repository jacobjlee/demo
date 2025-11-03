# Debug Guide - Troubleshooting "No Response on Click"

## Quick Troubleshooting Steps

### Step 1: Check Browser Console (Most Important!)

1. **Open browser developer tools**:
   - Press `F12` or right-click page → "Inspect"
   - Switch to **"Console"** tab

2. **Click the "Generate Outfit" button**

3. **Check console output**:
   - If you see `🔵 Button clicked! Starting outfit generation...` → Button click is working
   - If you see `📤 Sending request...` → Request has been sent
   - If you see error messages (red text) → **Copy the error message and tell me**

### Step 2: Check Network Requests

1. In developer tools, switch to **"Network"** tab
2. **Clear previous request records** (click 🚫 icon)
3. **Click the "Generate Outfit" button**
4. Check if there's a `/recommendations/` request:
   - ✅ **If there's a request**: Click it and check:
     - Status Code: Should be 200
     - Response: View returned data
     - Preview: View formatted JSON
   - ❌ **If there's no request**: Request was never sent (might be a JavaScript error)

### Step 3: Check if Backend is Running

1. **Open backend terminal window** and check:
   - Does it show `Running on http://0.0.0.0:5000`
   - Are there any error messages (red text)

2. **Test backend manually**:
   - Open a new browser tab
   - Visit: `http://localhost:5000/health`
   - Should see: `{"status":"healthy",...}`
   - If visit fails → **Backend is not running!**

### Step 4: Check if Frontend Shows Errors

Check if the page displays **red error messages**:
- If yes → Error message will tell you the problem
- If no → Request might still be processing, or error handling wasn't triggered

## Common Issues and Solutions

### Issue 1: Console shows "Failed to fetch" or "NetworkError"

**Cause**: Cannot connect to backend server

**Solution**:
1. ✅ Ensure backend is running: `cd backend && pdm run python wsgi.py`
2. ✅ Check if backend is on port 5000: Visit `http://localhost:5000/health`
3. ✅ Restart backend server
4. ✅ Check if firewall is blocking connections

### Issue 2: Console shows "404 Not Found"

**Cause**: API path is incorrect or Next.js rewrite didn't take effect

**Solution**:
1. ✅ Check if `frontend/next.config.ts` has `/recommendations/:path*` rewrite rule
2. ✅ Restart frontend server: `cd frontend && npm run dev`
3. ✅ Try direct access: `http://localhost:5000/recommendations/` (will error, but confirms backend route exists)

### Issue 3: No response after clicking button (no console logs either)

**Cause**: JavaScript event not bound or component didn't reload

**Solution**:
1. ✅ **Refresh page** (`Ctrl+R` or `F5`)
2. ✅ **Hard refresh** (`Ctrl+Shift+R` to clear cache)
3. ✅ Check browser console for other JavaScript errors
4. ✅ Check if `CircleButton` component correctly passes `onClick` prop

### Issue 4: Backend shows database errors

**Cause**: Database not configured or not connected

**Solution**:
1. ✅ Check if `backend/.env` file exists
2. ✅ Check if database configuration is correct
3. ✅ Ensure PostgreSQL is running
4. ✅ Or temporarily use SQLite (requires code changes)

### Issue 5: Button shows "Generating..." but hangs

**Cause**: Backend processing takes too long or is stuck

**Solution**:
1. ✅ Check backend terminal for log output
2. ✅ Check if backend is processing the request (will have request logs)
3. ✅ Wait longer (first run may take longer)
4. ✅ Check backend for error stack traces

## Complete Test Checklist

Check the following items in order:

- [ ] Backend server is running (`pdm run python wsgi.py`)
- [ ] Backend responds to health check (`http://localhost:5000/health` returns 200)
- [ ] Frontend server is running (`npm run dev`)
- [ ] Browser console has no red errors
- [ ] After clicking button, console shows `🔵 Button clicked!`
- [ ] Network tab shows `/recommendations/` request
- [ ] Request status code is 200
- [ ] Response contains `results` and `weather` fields

## If Still Unable to Resolve

Please provide the following information:

1. **Complete browser console output** (screenshot or copy text)
2. **Request details in Network tab** (especially status code and response)
3. **Backend terminal output** (last 10-20 lines)
4. **Specific symptom description**:
   - Does button respond? (Does it change to "Generating..."?)
   - Are there error messages on the page?
   - Does it navigate to results page?

Send me this information and I'll help you troubleshoot further!
