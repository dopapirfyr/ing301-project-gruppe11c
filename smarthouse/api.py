import os
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException, Response
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from tests.demo_house import DEMO_HOUSE

from smarthouse.domain import Actuator, Measurement, Sensor
from smarthouse.dto import (
    ActuatorStateInfo,
    DeviceInfo,
    FloorInfo,
    RoomInfo,
    SmartHouseInfo,
)

app = FastAPI()

smarthouse = DEMO_HOUSE

if not (Path.cwd() / "www").exists():
    os.chdir(Path.cwd().parent)
if (Path.cwd() / "www").exists():
    # http://localhost:8000/welcome/index.html
    app.mount("/static", StaticFiles(directory="www"), name="static")


# http://localhost:8000/ -> welcome page
@app.get("/")
def root():
    return RedirectResponse("/static/index.html")


# Health Check / Hello World
@app.get("/hello")
def hello(name: str = "world"):
    return {"hello": name}


def _get_floor_or_404(fid: int):
    for floor in smarthouse.get_floors():
        if floor.level == fid:
            return floor
    raise HTTPException(status_code=404, detail="Floor not found")


def _get_room_or_404(fid: int, rid: int):
    floor = _get_floor_or_404(fid)
    for room in floor.rooms:
        if room.rid == rid:
            return room
    raise HTTPException(status_code=404, detail="Room not found")


def _get_device_or_404(uuid: str):
    device = smarthouse.get_device_by_id(uuid)
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")
    return device


def _get_sensor_or_404(uuid: str) -> Sensor:
    device = _get_device_or_404(uuid)
    if not device.is_sensor():
        raise HTTPException(status_code=404, detail="Sensor not found")
    return device


def _get_actuator_or_404(uuid: str) -> Actuator:
    device = _get_device_or_404(uuid)
    if not device.is_actuator():
        raise HTTPException(status_code=404, detail="Actuator not found")
    return device


#
# API endpoints for the smarthouse structural resources
#

@app.get("/smarthouse")
def get_smarthouse_info() -> SmartHouseInfo:
    """
    This endpoint returns an object that provides information
    about the general structure of the smarthouse.
    """
    return SmartHouseInfo.from_obj(smarthouse)


@app.get("/smarthouse/floor")
def get_floors() -> list[FloorInfo]:
    return [FloorInfo.from_obj(x) for x in smarthouse.get_floors()]


@app.get("/smarthouse/floor/{fid}")
def get_floor(fid: int) -> Response:
    floor = _get_floor_or_404(fid)
    return JSONResponse(content=jsonable_encoder(FloorInfo.from_obj(floor)))


@app.get("/smarthouse/floor/{fid}/room")
def get_rooms(fid: int) -> list[RoomInfo]:
    floor = _get_floor_or_404(fid)
    return [RoomInfo.from_obj(room) for room in floor.rooms]


@app.get("/smarthouse/floor/{fid}/room/{rid}")
def get_room(fid: int, rid: int) -> Response:
    room = _get_room_or_404(fid, rid)
    return JSONResponse(content=jsonable_encoder(RoomInfo.from_obj(room)))


@app.get("/smarthouse/device")
def get_devices() -> list[DeviceInfo]:
    return [DeviceInfo.from_obj(device) for device in smarthouse.get_devices()]


@app.get("/smarthouse/device/{uuid}")
def get_device(uuid: str) -> Response:
    device = _get_device_or_404(uuid)
    return JSONResponse(content=jsonable_encoder(DeviceInfo.from_obj(device)))


#
# API endpoints for sensors resources
#

@app.get("/smarthouse/sensor/{uuid}")
def get_sensor(uuid: str) -> Response:
    sensor = _get_sensor_or_404(uuid)
    return JSONResponse(content=jsonable_encoder(DeviceInfo.from_obj(sensor)))


@app.get("/smarthouse/sensor/{uuid}/current")
def read_measurement(uuid: str) -> Response:
    sensor = _get_sensor_or_404(uuid)
    measurement = sensor.get_current()
    if measurement is None:
        return Response(status_code=404)
    return JSONResponse(content=jsonable_encoder(measurement))


@app.put("/smarthouse/sensor/{uuid}/current")
def update_sensor_measurement(uuid: str, measurement: Measurement) -> Response:
    sensor = _get_sensor_or_404(uuid)
    sensor.set_current(measurement)
    return JSONResponse(content=jsonable_encoder(sensor.get_current()))


@app.delete("/smarthouse/sensor/{uuid}/current")
def delete_measurement(uuid: str) -> Response:
    sensor = _get_sensor_or_404(uuid)
    sensor.current = None
    return Response(status_code=204)


#
# API endpoints for actuator resources
#

@app.get("/smarthouse/actuator/{uuid}/state")
def read_actuator_state(uuid: str) -> Response:
    actuator = _get_actuator_or_404(uuid)
    state = "on" if actuator.is_active() else "off"
    return JSONResponse(content=jsonable_encoder(ActuatorStateInfo(state=state)))


@app.put("/smarthouse/actuator/{uuid}/state")
def update_sensor_state(uuid: str, target_state: ActuatorStateInfo) -> Response:
    actuator = _get_actuator_or_404(uuid)

    if target_state.state == "on":
        actuator.turn_on()
    else:
        actuator.turn_off()

    state = "on" if actuator.is_active() else "off"
    return JSONResponse(content=jsonable_encoder(ActuatorStateInfo(state=state)))


if __name__ == '__main__':
    uvicorn.run(app, host="127.0.0.1", port=8000)
