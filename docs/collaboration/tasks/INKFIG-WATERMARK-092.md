# INKFIG-WATERMARK-092

Use the input time base on the video encoder and reuse static watermark layers. Monitor SQS age, dead letters and worker errors in CloudWatch.

The main backend 82660d4 and web 17fe253 are on main. Updated ExhibitionMediaWorker and the three CloudWatch alarms directly through AWS. No EC2, concurrency or storage configuration change. No schema or contract changes. The encoder rounded distinct source timestamps together on a variable-rate MP4. The media worker now preserves them. Existing SQS retries and permission checks remain in effect.

pytest (443 passed, 5 skipped)

mypy (158 files)

sam validate --region eu-west-1

sam build ExhibitionMediaWorker --build-dir ../wm092-final

Reproduced the variable-rate timestamp collision and verified a marked output of 494 frames with increasing timestamps and audio.

Requeued one approved submission. Production render completed in 8.525 s plus 2.149 s initialization. All 17 approved images and 4 approved videos had ready media for their current logos. Old retries returned in under 100 ms each. Both queues drained.

The dashboard alarms have no email subscription. Rendering still takes time. The browser stops after 14 checks, roughly three minutes in the foreground. A later revisit can check again. To roll back, restore the preceding worker artifact and stack template. This can reintroduce the timestamp failure.
