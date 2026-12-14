#!/bin/sh
# Fake builder: gen.sh's edit and report, plus a Latin-1 file ("Grüße" in ISO-8859-1), normal in Java resource bundles.
printf 'greeting=Gr\374\337e\n' > messages_de.properties
exec sh "$(dirname "$0")/gen.sh"
