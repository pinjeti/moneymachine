from enum import Enum
import lgpio
import time

print("""
=====================================
        WELCOME TO
      THE MONEY MACHINE
=====================================
""")

USERS = {
    "Sam": "0001",
    "John": "0002",
    "Jill": "0003",
    "Smith": "0004",
    "Phil": "0005",
    "Nancy": "0006",
}

withdraw_log = {name: 0 for name in USERS}


BUTTON_PIN = 26

SERVO_PIN = 18
SERVO_FREQUENCY = 50

SPIN_DUTY = 10.0
# May need fine-tuning
STOP_DUTY = 7.5


def spin_servo(h, duration_s: int = 1):
    """Spins an FS90R continuous servo."""
    # Start rotation
    lgpio.tx_pwm(h, SERVO_PIN, SERVO_FREQUENCY, SPIN_DUTY)

    # Approximate time for one revolution (calibrate for your servo)
    time.sleep(duration_s)

    # Stop servo
    lgpio.tx_pwm(h, SERVO_PIN, 0, 0)


DEBUG = True

DEBOUNC_S = 0.2
last_time = 0


class MMState(Enum):
    WAIT_FOR_PRESS = 1
    AUTH_USER = 2
    SESSION = 3


def main():
    # Open the first GPIO chip (for Raspberry Pi)
    handle = lgpio.gpiochip_open(0)
    if handle < 0:
        print(f"Error opening GPIO chip: {handle}")
        return

    # Set the servo GPIO pin to PWM mode
    lgpio.gpio_claim_output(handle, SERVO_PIN)

    # Set the button gpio pin as input with pull-up resistor
    lgpio.gpio_claim_input(handle, BUTTON_PIN, lgpio.SET_PULL_UP)
    lgpio.gpio_claim_alert(handle, BUTTON_PIN, lgpio.RISING_EDGE)

    state = MMState.WAIT_FOR_PRESS
    user = None

    def update_state(chip, gpio, level, tick):
        nonlocal state

        if gpio != BUTTON_PIN or level != 1:
            return

        if state == MMState.WAIT_FOR_PRESS:
            if DEBUG:
                print("[DEBUG] Setting state to AUTH_USER")
            state = MMState.AUTH_USER

    cb = lgpio.callback(handle, BUTTON_PIN, lgpio.RISING_EDGE, update_state)

    try:
        while True:
            if state == MMState.WAIT_FOR_PRESS:
                continue

            if state == MMState.AUTH_USER:
                print("\nWhich user is present?")
                for name in USERS:
                    print(f" - {name}")

                selected = input("Enter your name: ").strip()

                if selected not in USERS:
                    print("Invalid user. Try again.")
                    continue

                passcode = input("Enter your 4-digit passcode: ").strip()

                if passcode == USERS[selected]:
                    print(f"Access granted. Welcome, {selected}!\n")
                    if DEBUG:
                        print("[DEBUG] Setting state to SESSION")
                        user = selected
                        state = MMState.SESSION
                else:
                    print("Incorrect passcode. Try again.")

                continue

            if state == MMState.SESSION:
                assert user is not None

                cmd = (
                    input("Type 'LOVE' to withdraw money or 'end' to finish: ")
                    .strip()
                    .lower()
                )

                if cmd == "love":
                    print("Dispensing money... Please wait.")
                    spin_servo(handle)
                    print("Money dispensed!\n")
                    withdraw_log[user] += 1
                elif cmd == "end":
                    print(f"Session ended. Goodbye, {user}!\n")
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
