"""Separate bounded camera and delivery queues keep slow model checks off the alert path."""

import asyncio
import logging

services = {"telegram": "off", "camera": "off", "camera_source": "off"}


def reset():
    global queues
    queues = {"camera": asyncio.Queue(maxsize=32), "messages": asyncio.Queue(maxsize=128)}


reset()


def emit(topic, **data):
    from . import db
    if topic != "vision" and db.current_org.get():
        from .bot import selected_org
        if db.current_org.get()!=selected_org():
            return
    channel = "camera" if topic == "vision" else "messages"
    try:
        queues[channel].put_nowait((topic, data))
    except asyncio.QueueFull:
        logging.warning("Event queue full: %s", channel)


async def consume(queue, manager, bot):
    while True:
        topic, payload = await queue.get()
        try:
            if topic == "vision":
                await manager.camera(**payload)
            else:
                await asyncio.wait_for(bot.notify(topic, **payload), timeout=8)
        except Exception as exc:
            logging.warning("Event delivery failed: %s", type(exc).__name__)
        finally:
            queue.task_done()


async def dispatch(manager, bot):
    await asyncio.gather(*(consume(queue, manager, bot) for queue in queues.values()))
