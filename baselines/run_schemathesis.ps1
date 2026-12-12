# usage: .\baselines\run_schemathesis.ps1
schemathesis run http://localhost:12031/openapi.json --checks all -H "Authorization: Bearer test-token" 2>&1 | Tee-Object -FilePath runs\schemathesis_output.txt
