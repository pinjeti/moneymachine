from enum import Enum
from pathlib import Path
import shutil
import lgpio
import time


DEBUG = False

WITHDRAW_CODE = "+"
FINISH_CODE = "-"

# Button config
BUTTON_PIN = 26

# Servo config
SERVO_PIN = 18
SERVO_FREQUENCY = 50
SPIN_DUTY = 10.0
## May need fine-tuning
STOP_DUTY = 7.5


USER_PINS = (
    "0374",
    "5829",
    "6410",
    "9031",
    "1278",
    "4502",
    "8967",
    "7104",
    "2659",
    "3840",
    "5193",
    "8720",
    "6481",
    "7305",
    "2914",
    "8062",
    "1547",
    "4609",
    "9385",
    "2071",
    "5730",
    "6894",
    "7412",
    "8106",
    "9253",
    "3328",
    "1047",
    "2683",
    "5971",
    "7490",
)
ADMIN_PIN = "4200"

PINS = (ADMIN_PIN, *USER_PINS)
ADMIN_PIN_IDX = 0

if len(set(PINS)) != len(PINS):
    raise ValueError("Duplicate pins found")

print("""
=====================================
        WELCOME TO
      THE MONEY MACHINE
=====================================
""")


def print_debug(s: str) -> None:
    if DEBUG:
        print(s)


class WithdrawLog:
    def __init__(self, log_file: str | Path = "withdrawals.log"):
        self.log_file = Path(log_file)
        self.withdrawals = [0] * len(PINS)
        print_debug(f"log file set to {log_file}")

        if self.log_file.exists():
            print_debug("reading existing log file")
            with open(self.log_file, "r") as f:
                self.withdrawals = [int(i) for i in f if i]
        else:
            print_debug("creating new log file")
            self.write_log()

    def increment_withdrawals(self, idx: int) -> None:
        self.withdrawals[idx] += 1
        print_debug(f"incrementing user {idx}, now at {self.withdrawals[idx]}")
        self.write_log()

    def write_log(self):
        tmp_file = self.log_file.with_suffix(".tmp")
        if self.log_file.exists():
            shutil.copy(self.log_file, tmp_file)
        with open(self.log_file, "w") as f:
            f.write("\n".join(map(str, self.withdrawals)))
        tmp_file.unlink(missing_ok=True)

    def print_withdrawals(self):
        print("Withdrawals:")
        for idx, count in enumerate(self.withdrawals):
            print(f"- user {idx}: {count}")


def spin_servo(h, duration_s: int = 1):
    """Spin an FS90R continuous servo."""
    lgpio.tx_pwm(h, SERVO_PIN, SERVO_FREQUENCY, SPIN_DUTY)
    time.sleep(duration_s)
    lgpio.tx_pwm(h, SERVO_PIN, 0, 0)


class MMState(Enum):
    WAIT_FOR_PRESS = 1
    AUTH_USER = 2
    SESSION = 3


def main():
    # Open the first GPIO chip (for Raspberry Pi)
    handle = lgpio.gpiochip_open(0)
    if handle < 0:
        raise RuntimeError(f"Error opening GPIO chip: {handle}")

    # Set the servo GPIO pin to PWM mode
    lgpio.gpio_claim_output(handle, SERVO_PIN)

    # Set the button gpio pin as input with pull-up resistor
    lgpio.gpio_claim_input(handle, BUTTON_PIN, lgpio.SET_PULL_UP)
    lgpio.gpio_claim_alert(handle, BUTTON_PIN, lgpio.RISING_EDGE)

    withdraw_log = WithdrawLog()
    state = MMState.WAIT_FOR_PRESS
    user_idx = None

    def update_state(chip, gpio, level, tick):
        nonlocal state

        if gpio != BUTTON_PIN or level != 1:
            return

        if state == MMState.WAIT_FOR_PRESS:
            print_debug("setting state to AUTH_USER")
            state = MMState.AUTH_USER

    cb = lgpio.callback(handle, BUTTON_PIN, lgpio.RISING_EDGE, update_state)

    try:
        while True:
            if state == MMState.WAIT_FOR_PRESS:
                continue

            if state == MMState.AUTH_USER:
                pin = input("Enter your 4-digit passcode: ").strip()

                if pin in PINS or pin == ADMIN_PIN:
                    print("Access granted.\n")
                    print_debug("Setting state to SESSION")
                    user_idx = PINS.index(pin)
                    state = MMState.SESSION
                else:
                    print("Incorrect passcode. Try again.")

                continue

            if state == MMState.SESSION:
                assert user_idx is not None

                if user_idx == ADMIN_PIN_IDX:
                    withdraw_log.print_withdrawals()
                    state = MMState.WAIT_FOR_PRESS
                    continue

                cmd = (
                    input(
                        f"Type '{WITHDRAW_CODE}' to withdraw money or "
                        f"'{FINISH_CODE}' to finish: "
                    )
                    .strip()
                    .lower()
                )

                if cmd == WITHDRAW_CODE:
                    print("Dispensing money... Please wait.")
                    spin_servo(handle)
                    print("Money dispensed!\n")
                    withdraw_log.increment_withdrawals(user_idx)
                elif cmd == FINISH_CODE:
                    print("Session ended. Goodbye!\n")
                    state = MMState.WAIT_FOR_PRESS
                else:
                    print("Invalid input. Try again.")

                continue

            time.sleep(1)
    finally:
        cb.cancel()
        lgpio.gpiochip_close(handle)


if __name__ == "__main__":
    main()
