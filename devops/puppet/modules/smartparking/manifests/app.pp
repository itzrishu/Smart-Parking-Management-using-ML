class smartparking::app {
  group { 'smartparking':
    ensure => present,
    system => true,
  }

  user { 'smartparking':
    ensure     => present,
    gid        => 'smartparking',
    system     => true,
    home       => '/opt/smartparking',
    shell      => '/usr/sbin/nologin',
    managehome => false,
    require    => Group['smartparking'],
  }

  package { 'python3':
    ensure => installed,
  }

  file { '/opt/smartparking':
    ensure  => directory,
    owner   => 'smartparking',
    group   => 'smartparking',
    mode    => '0750',
    require => User['smartparking'],
  }

  file { '/etc/systemd/system/smartparking.service':
    ensure  => file,
    owner   => 'root',
    group   => 'root',
    mode    => '0644',
    content => template('smartparking/smartparking.service.erb'),
    notify  => Exec['smartparking-systemd-daemon-reload'],
  }

  exec { 'smartparking-systemd-daemon-reload':
    command     => '/bin/systemctl daemon-reload',
    refreshonly => true,
    notify      => Service['smartparking'],
  }

  service { 'smartparking':
    ensure    => running,
    enable    => true,
    require   => [File['/opt/smartparking'], File['/etc/systemd/system/smartparking.service']],
    subscribe => File['/etc/systemd/system/smartparking.service'],
  }
}