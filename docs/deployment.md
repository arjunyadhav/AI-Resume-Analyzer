# Deployment

The Dockerfile builds the React assets and packages them alongside the FastAPI application. Serve the dashboard and API from the same HTTPS origin.

## Build and launch

```sh
docker build -t resume-analyzer:local .
docker run --rm -p 127.0.0.1:8000:8000 -e PORT=8000 resume-analyzer:local
```

For a managed container platform, configure it to build the root Dockerfile, expose the injected `PORT` (default 8000), and use `/api/health` for health checks. There is no database, persistent storage, or API secret to configure. The platform should terminate TLS. Set the proxy body limit to at least 6 MB so the application can enforce its 5 MB document limit with a readable error.

For a public deployment, configure ingress rate limits and keep request bodies out of proxy and error logs. Start with a single replica and measure memory and CPU with your expected document mix. Allocate temporary space for multipart uploads. The container runs as a non-root user and bounds concurrent requests. Keep dependencies and the base images current and rebuild regularly.

## Release verification

1. Confirm GitHub Actions passes on the commit to deploy.
2. Confirm the service responds to `GET /api/health` and the dashboard loads over HTTPS.
3. Analyze one text-based PDF and one DOCX with a job description.
4. Verify a required skill gap appears and the PDF report downloads.
5. Check the dashboard on a phone and switch to dark mode.
6. Keep the previous image available for rollback. There are no database migrations.

The workflow validates builds and starts a container for a smoke test. Deployment is a separate release action.

