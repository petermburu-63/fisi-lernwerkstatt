#Requires -Version 5.1

BeforeAll {
    . "$PSScriptRoot/Get-SecurityBaseline.ps1"
}

Describe 'ConvertFrom-NetAccountsOutput' {
    It 'parses English net accounts output with Unlimited and Never' {
        $sample = @(
            'Minimum password age (days):                          1',
            'Maximum password age (days):                          Unlimited',
            'Minimum password length:                              14',
            'Lockout threshold:                                    Never'
        )
        $parsed = ConvertFrom-NetAccountsOutput -Lines $sample
        $parsed.min_password_length | Should -Be 14
        $parsed.forced_periodic_expiry_days | Should -Be 0
        $parsed.max_failed_attempts | Should -Be 0
    }

    It 'parses German net accounts output with numeric lockout' {
        $sample = @(
            'Minimales Kennwortalter (Tage):                       1',
            'Maximales Kennwortalter (Tage):                       90',
            'Minimale Kennwortlaenge:                              12',
            'Sperrschwelle:                                        5'
        )
        $parsed = ConvertFrom-NetAccountsOutput -Lines $sample
        $parsed.min_password_length | Should -Be 12
        $parsed.forced_periodic_expiry_days | Should -Be 90
        $parsed.max_failed_attempts | Should -Be 5
    }
}

Describe 'Build-BaselineReport' {
    It 'prefers Active Directory password policy over local net accounts' {
        $local = [PSCustomObject]@{
            min_password_length         = 8
            forced_periodic_expiry_days = 90
            max_failed_attempts         = 0
        }
        $ad = [ordered]@{
            domain_dns_root             = 'lab.example'
            domain_mode                 = 'Windows2016Domain'
            domain_admins_count         = 2
            min_password_length         = 14
            forced_periodic_expiry_days = 0
            max_failed_attempts         = 5
        }
        $report = Build-BaselineReport -EnvironmentName 'dc01' `
            -PasswordPolicy $local `
            -FirewallProfiles $null `
            -SmbHardening $null `
            -RdpLlmnr $null `
            -Defender $null `
            -ActiveDirectory $ad

        $report.min_password_length | Should -Be 14
        $report.forced_periodic_expiry_days | Should -Be 0
        $report.max_failed_attempts | Should -Be 5
        $report._raw_sources.password_policy_source | Should -Be 'ad_default_domain_policy'
        $report._manual_review_required.Count | Should -Be 5
    }
}
