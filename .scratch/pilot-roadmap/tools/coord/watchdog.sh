#!/bin/bash
# Hourly watchdog: sleeps one hour, then exits so that the coordinator does a full status check.
sleep 3600
echo HOURLY-CHECK
