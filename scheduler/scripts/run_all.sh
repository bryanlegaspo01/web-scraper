#!/bin/bash
# Run all enabled sites

python -m cli.main run california/los_angeles
python -m cli.main run california/san_francisco
python -m cli.main run texas/harris
python -m cli.main run texas/dallas
python -m cli.main run florida/miami_dade
python -m cli.main run ohio/franklin
python -m cli.main run florida/marion

