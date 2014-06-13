#!/usr/bin/perl
use strict;
use warnings;
use Parser::Config;
use Parser::Layout;

my %CMDLINE_OPTS;

my %COMMANDS = (
    nor => {
        init => "sf probe",
        erase => "sf erase 0x%08x +0x%08x",
	write => "sf write \$fileaddr 0x%08x 0x%08x",
    },
    nand => {
        set_layout => "ipq_nand %s",
        erase => "nand erase 0x%08x 0x%08x",
        write => "nand write \$fileaddr 0x%08x 0x%08x",
    },
);

sub write_script($$$) {
    my $fh = shift;
    my $layout = shift;
    my $cfg = shift;

    printf $fh ("set imgaddr \${fileaddr}\n");
    printf $fh ($COMMANDS{$cfg->{flash_type}}->{init}."\n")
            if exists($COMMANDS{$cfg->{flash_type}}->{init});
    printf $fh ("\n");

    foreach ($cfg->get_partitions_list()) {
        printf $fh ("# $_\n");

        printf $fh ($COMMANDS{$cfg->{flash_type}}->{set_layout} . "\n",
                    $cfg->get_layout($_))
                if exists($COMMANDS{$cfg->{flash_type}}->{set_layout});

        printf $fh ("imxtract \$imgaddr $_ || exit 1\n");

        printf $fh ($COMMANDS{$cfg->{flash_type}}->{erase} . " || exit 1\n",
                    $layout->get_offset($_), $layout->get_size($_));
        printf $fh ($COMMANDS{$cfg->{flash_type}}->{write} . " || exit 1\n",
                    $layout->get_offset($_), $layout->get_size($_));

        printf $fh ("\n");
    }

    printf $fh ("echo \"Flashing complete with success\"\n");
}

sub process_config() {
    my $cfg = Parser::Config->new($CMDLINE_OPTS{config});
    my $layout = Parser::Layout->new($CMDLINE_OPTS{layout});
    my $out = exists($CMDLINE_OPTS{out}) ?
                $CMDLINE_OPTS{out} : $cfg->get_output_filename();

    $layout->set_sector_size($cfg->{sector_size});
    $layout->set_flash_size($cfg->{flash_size});
    open (my $fh, '>', $out) or die ("Can't open out.scr\n");
    write_script($fh, $layout, $cfg);
    close($fh);
}

sub parse_options() {
    while (my $arg = shift @ARGV) {
        $arg =~ /-c/ and $CMDLINE_OPTS{config} = shift @ARGV;
        $arg =~ /-l/ and $CMDLINE_OPTS{layout} = shift @ARGV;
        $arg =~ /-o/ and $CMDLINE_OPTS{out} = shift @ARGV;
    }

    exists($CMDLINE_OPTS{config})
        or die "Please specify a config file using \"-c config.xml\"";
    exists($CMDLINE_OPTS{layout})
        or die "Please specify a layout file using \"-l layout.xml\"";
}

parse_options();
process_config();
