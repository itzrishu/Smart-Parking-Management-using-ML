class smartparking::nagios_agent {
  package { 'nagios-nrpe-server':
    ensure => installed,
  }

  file { '/usr/local/lib/nagios/plugins':
    ensure => directory,
    owner  => 'root',
    group  => 'root',
    mode   => '0755',
  }

  file { '/usr/local/lib/nagios/plugins/check_app_health.py':
    ensure  => file,
    owner   => 'root',
    group   => 'root',
    mode    => '0755',
    source  => 'puppet:///modules/smartparking/check_app_health.py',
    require => File['/usr/local/lib/nagios/plugins'],
    notify  => Service['nagios-nrpe-server'],
  }

  file { '/usr/local/lib/nagios/plugins/check_memory.sh':
    ensure  => file,
    owner   => 'root',
    group   => 'root',
    mode    => '0755',
    source  => 'puppet:///modules/smartparking/check_memory.sh',
    require => File['/usr/local/lib/nagios/plugins'],
    notify  => Service['nagios-nrpe-server'],
  }

  file { '/usr/local/lib/nagios/plugins/check_uptime.sh':
    ensure  => file,
    owner   => 'root',
    group   => 'root',
    mode    => '0755',
    source  => 'puppet:///modules/smartparking/check_uptime.sh',
    require => File['/usr/local/lib/nagios/plugins'],
    notify  => Service['nagios-nrpe-server'],
  }

  file { '/etc/nagios/nrpe.d/smartparking.cfg':
    ensure  => file,
    owner   => 'root',
    group   => 'root',
    mode    => '0644',
    content => template('smartparking/nrpe.cfg.erb'),
    notify  => Service['nagios-nrpe-server'],
  }

  service { 'nagios-nrpe-server':
    ensure  => running,
    enable  => true,
    require => Package['nagios-nrpe-server'],
  }
}