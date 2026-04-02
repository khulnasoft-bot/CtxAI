from helpers.api import ApiHandler, Request, Response
from helpers import errors, git, settings
import time
from agent import AgentContext

class HealthCheck(ApiHandler):

    @classmethod
    def requires_auth(cls) -> bool:
        return False

    @classmethod
    def requires_csrf(cls) -> bool:
        return False

    @classmethod
    def get_methods(cls) -> list[str]:
        return ["GET", "POST"]

    async def process(self, input: dict, request: Request) -> dict | Response:
        try:
            # Basic health info
            health_data = {
                "status": "healthy",
                "timestamp": int(time.time()),
                "version": settings.get_settings().get("version", "unknown"),
                "active_contexts": len(AgentContext.all()),
            }

            # Git info
            try:
                gitinfo = git.get_git_info()
                health_data["git"] = gitinfo
            except Exception as e:
                health_data["git_error"] = errors.error_text(e)

            # Check if we can access settings (basic functionality test)
            try:
                current_settings = settings.get_settings()
                health_data["settings_loaded"] = True
            except Exception as e:
                health_data["status"] = "unhealthy"
                health_data["settings_error"] = errors.error_text(e)

            return health_data

        except Exception as e:
            return Response(
                f'{{"status": "unhealthy", "error": "{errors.error_text(e)}"}}',
                status=503,
                mimetype="application/json"
            )
