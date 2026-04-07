"""
Webhook Manager
Handles sending webhook notifications on claim processing completion.
"""
import aiohttp
import json
from typing import Optional, Dict, Any
import asyncio

from app.config import settings
from app.utils.logging import get_logger

logger = get_logger(__name__)


class WebhookManager:
    """
    Manages webhook notifications for claim processing completion.
    Handles retries and error handling.
    """
    
    @staticmethod
    async def send_webhook(
        webhook_url: str,
        payload: Dict[str, Any],
        retry_count: int = 0
    ) -> bool:
        """
        Send webhook notification with retry logic.
        
        Args:
            webhook_url: Target webhook URL
            payload: JSON payload to send
            retry_count: Current retry attempt
        
        Returns:
            True if successful, False otherwise
        """
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    webhook_url,
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=10),
                    headers={
                        "Content-Type": "application/json",
                        "X-Webhook-Secret": settings.webhook_secret,
                    }
                ) as response:
                    
                    if response.status in [200, 201]:
                        logger.info(
                            "Webhook sent successfully",
                            webhook_url=webhook_url,
                            status=response.status
                        )
                        return True
                    
                    elif response.status >= 500 and retry_count < settings.webhook_retry_attempts:
                        # Retry on server errors
                        await asyncio.sleep(2 ** retry_count)  # Exponential backoff
                        return await WebhookManager.send_webhook(
                            webhook_url,
                            payload,
                            retry_count + 1
                        )
                    
                    else:
                        logger.warning(
                            "Webhook failed",
                            webhook_url=webhook_url,
                            status=response.status
                        )
                        return False
        
        except asyncio.TimeoutError:
            logger.error("Webhook timeout", webhook_url=webhook_url)
            return False
        except Exception as e:
            logger.error(
                "Webhook error",
                webhook_url=webhook_url,
                error=str(e)
            )
            return False
    
    @staticmethod
    async def notify_completion(
        claim_id: str,
        job_id: str,
        status: str,
        webhook_url: Optional[str],
        extraction_result: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Send completion notification webhook.
        
        Args:
            claim_id: Claim identifier
            job_id: Celery job ID
            status: Processing status
            webhook_url: Target webhook URL
            extraction_result: Extraction results if available
        
        Returns:
            True if webhook was sent successfully
        """
        if not webhook_url:
            return True  # No webhook configured
        
        payload = {
            "claim_id": claim_id,
            "job_id": job_id,
            "status": status,
            "extraction_result": extraction_result,
            "timestamp": datetime.utcnow().isoformat(),
        }
        
        return await WebhookManager.send_webhook(webhook_url, payload)


# Import datetime at module level
from datetime import datetime
