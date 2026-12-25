
import secrets
import time
import json


class ChallengeGenerator:

    def __init__(self):

        self.random = secrets.SystemRandom()

        self.challenge_pool = [

            {
                "type": "BLINK",
                "instruction": "Blink your eyes 2 times",
                "target": 2,
                "timeout": 25
            },

            {
                "type": "BLINK",
                "instruction": "Blink your eyes 3 times",
                "target": 3,
                "timeout": 25
            },

            {
                "type": "MOUTH",
                "instruction": "Open and close your mouth",
                "timeout": 25
            },

            {
                "type": "EYE_CLOSURE",
                "instruction": "Close your eyes for 5 seconds",
                "duration": 5,
                "timeout": 30
            },

            {
                "type": "HEAD_LEFT",
                "instruction": "Slowly turn your head LEFT",
                "timeout": 30
            },

            {
                "type": "HEAD_RIGHT",
                "instruction": "Slowly turn your head RIGHT",
                "timeout": 30
            },

            {
                "type": "HEAD_UP",
                "instruction": "Slowly look UP",
                "timeout": 30
            },

            {
                "type": "HEAD_DOWN",
                "instruction": "Slowly look DOWN",
                "timeout": 30
            }

        ]

    def generate_challenges(self, count=3):

        groups = {}

        for challenge in self.challenge_pool:

            challenge_type = challenge["type"]

            if challenge_type not in groups:
                groups[challenge_type] = []

            groups[challenge_type].append(challenge)

        if not isinstance(count, int) or isinstance(count, bool):
            raise ValueError("Count must be an integer")

        if count < 1 or count > len(groups):
            raise ValueError("Invalid challenge count")

        selected_types = self.random.sample(
            list(groups.keys()),
            count
        )

        challenges = []

        for index, challenge_type in enumerate(
            selected_types, start=1
        ):

            challenge = self.random.choice(
                groups[challenge_type]
            ).copy()

            challenge["challenge_id"] = (
                secrets.token_hex(16)
            )

            challenge["order"] = index
            challenge["status"] = "PENDING"

            challenges.append(challenge)

        session = {

            "session_id": secrets.token_hex(32),

            "created_at": int(time.time()),

            "total_challenges": count,

            "total_timeout": sum(
                item["timeout"]
                for item in challenges
            ),

            "status": "PENDING",

            "challenges": challenges

        }

        return session


def main():

    generator = ChallengeGenerator()

    print("\n===== DEEPGUARD AI =====")
    print("RANDOM LIVENESS CHALLENGE GENERATOR")

    for index in range(3):

        session = generator.generate_challenges(
            count=3
        )

        print(
            f"\n===== TEST SESSION {index + 1} ====="
        )

        print(
            json.dumps(session, indent=4)
        )

    print("\nCHALLENGE GENERATION COMPLETED!")


if __name__ == "__main__":

    main()
