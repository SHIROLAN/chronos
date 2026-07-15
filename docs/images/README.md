# Screenshots

Screenshots are stored in `docs/images/`.

## Required Screenshots

To generate screenshots for documentation, run the application:

```bash
docker compose up --build -d
# Seed data
uv run python scripts/seed_data.py
```

### Dashboard (React Frontend)
Navigate to `http://localhost:3000`

Capture:
- Dashboard overview with metrics
- Event timeline page
- Replay state page
- Snapshot management page
- Consumer status page

### API Documentation
Navigate to `http://localhost:8000/docs`

Capture:
- Swagger UI overview
- Products endpoints
- Events endpoints
- Auth endpoints
- Replay endpoints
- Rollback endpoints

### Grafana Dashboards
Navigate to `http://localhost:3001` (admin/admin)

Capture:
- System Overview dashboard
- Event Processing dashboard
- Replay Performance dashboard
- Cache Performance dashboard
- Snapshot Monitoring dashboard
- Business Analytics dashboard

### Kafka UI
Navigate to `http://localhost:8080`

Capture:
- Topics overview
- Consumer groups
- Message view

### Redis Metrics
Capture from Grafana Redis dashboard or:
```bash
docker compose exec redis redis-cli INFO
```

## Capturing Screenshots

Use browser developer tools or tools like:
- **ShareX** (Windows)
- **Flameshot** (Linux)
- **CleanShot** (macOS)
- **Chrome DevTools** - Command+Shift+P -> "Capture screenshot"

## Animated GIFs

To create demonstration GIFs:

1. Record screen with [OBS Studio](https://obsproject.com/)
2. Convert to GIF with [FFmpeg](https://ffmpeg.org/):
   ```bash
   ffmpeg -i recording.mp4 -vf "fps=10,scale=800:-1:flags=lanczos" -c:v gif output.gif
   ```
3. Optimize with [gifsicle](https://www.lcdf.org/gifsicle/):
   ```bash
   gifsicle -O3 output.gif -o output-optimized.gif
   ```

### Suggested GIF Demonstrations

1. **Product Creation Flow**
   - Create a product via Swagger UI
   - Show the event appearing in real-time on the dashboard

2. **Replay Timeline**
   - Show a product with 5+ updates
   - Replay different versions
   - Show version comparison

3. **Rollback Operation**
   - Replay to version 2
   - Execute rollback
   - Verify state rollback in dashboard

4. **Snapshot Creation**
   - Create a snapshot via API
   - Show snapshot appearing in dashboard
   - Demonstrate faster replay with snapshot

5. **Live Dashboard**
   - Run seed script
   - Show dashboard metrics updating in real-time
   - Show WebSocket event stream

6. **Grafana Updates**
   - Show Grafana dashboard refreshing
   - Demonstrate metrics changing with operations
