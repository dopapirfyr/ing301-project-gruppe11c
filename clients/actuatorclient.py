import logging
import time

import requests

import common

log_format = "%(asctime)s: %(message)s"
logging.basicConfig(format=log_format, level=logging.INFO, datefmt="%H:%M:%S")

LIGHTBULB_CLIENT_SLEEP_TIME = 4


class ActuatorClient:
    """
    Actuator client representing the physical light bulb in the house
    using the cloud service to set is state
    """

    def __init__(self, did):
        self.did = did
        self.state = common.ActuatorState('off')

    def get_state(self) -> str:
        """
        This method sends a GET request to the cloud service to
        read/obtain the current state of the light bulb actuator.
        """

        logging.info(f"Actuator Client {self.did} retrieving state")
        url = common.BASE_URL + f"actuator/{self.did}/state"
        response = requests.get(url)
        response.raise_for_status()

        actuator_state = common.ActuatorState.from_json_str(response.text)
        self.state = actuator_state

        logging.info(f"Actuator Client {self.did} state is now {self.state.state}")
        return self.state.state

    def run(self):
        """
        This method runs in a loop reguarly sending a request to the cloud service
        to set the current state of the light bulb in accordance with the state
        in the cloud service
        """

        while True:
            self.get_state()
            time.sleep(LIGHTBULB_CLIENT_SLEEP_TIME)


if __name__ == '__main__':
    actuator = ActuatorClient(common.LIGHT_BULB_ACTUATOR_DID)
    actuator.run()
