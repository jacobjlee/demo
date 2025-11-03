# Enable AI Image Generation

## Configuration Steps

### 1. Add the following configuration to the backend `.env` file:

Open or create `backend/.env` file and add:

```bash
# Enable image generation
GENERATE_OUTFIT_IMAGES=true

# OpenAI API Key (get from https://platform.openai.com/api-keys)
OPENAI_API_KEY=sk-your-api-key-here
```

### 2. Get OpenAI API Key

1. Visit: https://platform.openai.com/api-keys
2. Log in to your OpenAI account
3. Click "Create new secret key"
4. Copy the generated API Key
5. Paste the API Key after `OPENAI_API_KEY` in the `.env` file

### 3. Restart Backend Server

After modifying the `.env` file, you need to restart the backend server:

```bash
# Stop current backend (Ctrl+C)
# Then restart
cd backend
pdm run python wsgi.py
```

### 4. Test

1. Click the "Generate Outfit" button in the frontend
2. Wait a few seconds (DALL-E image generation takes time)
3. If successful, you should see AI-generated outfit images instead of placeholders

## Important Notes

1. **API Costs**: DALL-E 3 costs approximately $0.04-0.12 per image, please be aware of costs
2. **Generation Time**: Each image generation takes 5-15 seconds
3. **API Limits**: Ensure your OpenAI account has sufficient quota

## Debugging

If images are not generated, check:

1. **Backend terminal logs**:
   - Should see `[ROUTE] Image generation failed: ...` if there's an error
   - Should see image URL if successful

2. **Environment variables**:
   ```bash
   # Test in backend directory
   python3 -c "import os; from dotenv import load_dotenv; load_dotenv(); print('GENERATE_OUTFIT_IMAGES:', os.getenv('GENERATE_OUTFIT_IMAGES')); print('OPENAI_API_KEY:', 'set' if os.getenv('OPENAI_API_KEY') else 'not set')"
   ```

3. **Frontend console**:
   - Check if the returned `image_url` is a real URL (not null)
   - Should be a URL like `https://oaidalleapiprodscus.blob.core.windows.net/...`

## Success Indicators

- Frontend displays real AI-generated images (not placeholders)
- Image URL points to OpenAI's server
- Backend logs show successful image generation
