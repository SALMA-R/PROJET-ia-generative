"""Sélection du profil local, sans modifier les secrets existants."""

import argparse

from dotenv import set_key


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=["academic", "light"])
    args = parser.parse_args()
    set_key(".env", "MAINTIDOC_PROFILE", args.profile)
    print(f"Profil {args.profile} sauvegardé. Redémarrer FastAPI pour appliquer.")


if __name__ == "__main__":
    main()
