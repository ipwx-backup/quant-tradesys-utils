#!/bin/bash

rsync -avPR --delete ~/projects/quant-tradesys-info-registry/data/./ ./quant_tradesys_utils/data/info_reg
