"""Every text in one of Apple's shared caches that has one of these words in it.

	python3 probes/find_names.py CACHE WORD [WORD ...]

It only reads the file. macOS has its caches in
/System/Volumes/Preboot/Cryptexes/OS/System/Library/dyld, and a Mac with a tvOS simulator
has the Apple TV's own code in /Library/Developer/CoreSimulator/Caches/dyld (the
dyld_sim_shared_cache files under tvOS). One file takes up to a minute.
"""
import mmap
import sys


def texts( path: str , words: list[ bytes ] ) -> set[ str ]:
	found = set()
	with open( path , "rb" ) as file , mmap.mmap( file.fileno() , 0 , access=mmap.ACCESS_READ ) as data:
		for word in words:
			at = data.find( word )
			while at >= 0:
				start = data.rfind( b"\0" , max( 0 , at - 150 ) , at ) + 1 or at
				end = data.find( b"\0" , at , at + 150 )
				found.add( data[ start:end if end > 0 else at + 60 ].decode( "latin1" ) )
				at = data.find( word , at + 1 )
	return found


if __name__ == "__main__":
	if len( sys.argv ) < 3:
		sys.exit( __doc__ )
	print( "\n".join( sorted( texts( sys.argv[ 1 ] , [ word.encode() for word in sys.argv[ 2: ] ] ) ) ) )
