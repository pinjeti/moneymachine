import lgpio
import time

# ================================
# MONEY MACHINE - Raspberry Pi ATM
# ================================
# Startup Splash Screen
print("""
=====================================
        WELCOME TO
      THE MONEY MACHINE
=====================================
""")

# --- User configuration ---
USERS = {
    "Sam": "0001",
    "John": "0002",
    "Jill": "0003",
    "Smith": "0004",
    "Phil": "0005",
    "Nancy": "0006",
}


def authenticate_user():
    """Prompts user selection and passcode authentication."""
    while True:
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
            return selected
        else:
            print("Incorrect passcode. Try again.")


# --- Logging dictionary ---
withdraw_log = {name: 0 for name in USERS}


def session_loop(h, username: str):
    """Main interaction loop for a logged-in user."""
    while True:
        cmd = (
            input("Type 'LOVE' to withdraw money or 'end' to finish: ").strip().lower()
        )

        if cmd == "love":
            print("Dispensing money... Please wait.")
            spin_servo(2)
            print("Money dispensed!\n")
            withdraw_log[username] += 1  # Log the withdrawal!\n")

        elif cmd == "end":
            print(f"Session ended. Goodbye, {username}!\n")
            break

        else:
            print("Invalid input. Try again.")


SERVO_PIN = 18
SERVO_FREQUENCY = 50

_DUTY = 10.0 


def spin_servo(h, duration_s: int = 2):
    """Spins an FS90R continuous servo roughly one full rotation."""
    # Start rotation
    lgpio.tx_pwm(h, SERVO_PIN, SERVO_FREQUENCY, _DUTY)

    # Approximate time for one revolution (calibrate for your servo)
    time.sleep(duration_s)

    # Stop servo
    lgpio.tx_pwm(h, SERVO_PIN, 0, 0)


def main():
    # Open the first GPIO chip (for Raspberry Pi)
    handle = lgpio.gpiochip_open(0)  
    if handle < 0:
        print(f"Error opening GPIO chip: {handle}")
        return

    # Set the GPIO pin to PWM mode
    lgpio.gpio_claim_output(handle, SERVO_PIN)

    try:
        while True:
            spin_servo(handle, 3)
            time.sleep(3)
    except KeyboardInterrupt:
        pass
    finally:
        lgpio.gpiochip_close(handle)


if __name__ == "__main__":
    main()
