from gate2 import root,run
path=root/'m2-baseline-01/services/vndservice-a17'
remote='/dev/tb371fc-vndservice-17'
run("shell","test ! -e "+remote)
run("push",str(path),remote)
try:
    if run("shell","sha256sum "+remote).split()[0]!='4ff78ab3e089cb5c797f0ffbf84d9012dffae68ff609759f546b2f3008b1daac':
        raise SystemExit("probe hash")
    print(run("shell","set -eu; chmod 700 "+remote+"; LD_LIBRARY_PATH=/vendor/lib64/a17-hals timeout 5 "+remote+" list"))
finally:
    run("shell","rm "+remote)
