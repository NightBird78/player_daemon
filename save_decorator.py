from functools import wraps

def save(func):
    @wraps(func)
    async def wrapper(*args, **kwargs):
        result = await func(*args, **kwargs)

        instance = args[0] if args else None

        instance.state.save(instance.to_dict)

        return result
    return wrapper