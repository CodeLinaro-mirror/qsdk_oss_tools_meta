package Parser::Config;
use strict;
use warnings;
use XML::Simple qw(:strict);

sub new($) {
    my $class = shift;
    my $file = shift;

    my $ref = XMLin($file,
                    ForceArray => [ 'partition' ],
                    KeyAttr => { });

    return bless $ref, $class;
}

sub get_output_filename() {
    my $self = shift;
    my $name = $self->{name};
    $name =~ s/ /-/g;
    return lc $name.".scr";
}

sub get_partitions_list() {
    my $self = shift;
    my @list;
    foreach (@{$self->{partition}}) {
        push (@list, $_->{name});
    }
    return @list;
}

1;
