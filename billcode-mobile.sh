#!/bin/sh
printf '\033]7501;state=blocked:app=billcode\033\\'
printf '%s\n' 'billcode phone check. Enter BILLCODE-MOBILE from Herdr Mobile.'
while IFS= read -r answer; do
    if [ "$answer" = BILLCODE-MOBILE ]; then
        printf '\033]7501;state=done:app=billcode\033\\'
        printf '%s\n' MOBILE-OK
        exit 0
    fi
    printf '%s\n' 'Enter the exact test marker.'
done
exit 2
