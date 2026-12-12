# usage: .\baselines\run_evomaster.ps1   (needs evomaster.jar next to main.py; run 5x with different seeds)
foreach ($seed in 1..5) {
  java -jar evomaster.jar --blackBox true --bbTargetUrl http://localhost:12031 `
    --bbSwaggerUrl http://localhost:12031/openapi.json --maxTime 60s --seed $seed `
    --outputFolder "runs\evomaster_seed$seed" 2>&1 | Tee-Object -FilePath "runs\evomaster_seed$seed.txt"
}
