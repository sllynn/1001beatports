1001beatports is a bridge between two websites:
+ https://www.1001tracklists.com/; and
+ https://www.beatport.com/

1001tracklists is a platform that allows listeners to document the tracks played in a particular set by their favourite DJs.

Beatport is a music streaming and purchase site. It has a slick integration with the DJ software Rekordbox that allows users of the two services to create playlists and mix them.

Given a 1001tracklists tracklist id, e.g. `1v7qu3n9`, the app will:
1. create a new playlist in Beatport;
2. iterate through the tracks that have been documented for the given 1001tracklists tracklis; and
3. for each track, use the Beatport search to find the same track on that site and add it to the new playlist.

I have no knowledge of the authentication options for both sites but I think we have to assume we'll need to use cookie auth or browser automation to login to both.

Beatport may have public APIs for search, playlist creation and updates etc., but I've never seen them documented.

1001beatports could be implemented as an app or an agent skill, whatever you evaluate as being an easier option.