# import redis

# redis_client = redis.Redis(
#     host="localhost",
#     port=6379,
#     decode_responses=True
# )

# def ratelimiter(){

# }
import time
import redis
from fastapi import HTTPException

redis_client = redis.Redis(
    host="localhost",
    port=6379,
    decode_responses=True
)

def rate_limit(
    key: str,
    limit: int,
    window: int
):
    """
    key    -> unique identifier (ip/user)
    limit -> max requests
    window -> time window in seconds
    """

    current_time = int(time.time())
    redis_key = f"rate_limit:{key}"

    # increase counter
    request_count = redis_client.incr(redis_key)

    # set expiry only once
    if request_count == 1:
        redis_client.expire(redis_key, window)

    # if limit exceeded
    if request_count > limit:
        ttl = redis_client.ttl(redis_key)
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded. Try again in {ttl} seconds"
        )
