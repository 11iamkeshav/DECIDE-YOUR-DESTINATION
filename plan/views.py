
from django.shortcuts import render
from .forms import TripForm

from google import genai
from google.genai import errors

import os
import re
import html
import requests
import markdown
import bleach


# -----------------------------------
# FETCH PHOTOS FROM WIKIMEDIA COMMONS
# -----------------------------------

def get_location_photos(location, limit=1):

    url = "https://commons.wikimedia.org/w/api.php"

    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": f"filetype:bitmap {location}",
        "gsrnamespace": 6,
        "gsrlimit": limit,
        "prop": "imageinfo",
        "iiprop": "url|extmetadata",
        "iiurlwidth": 700,
    }

    headers = {
        "User-Agent": "DecideYourDestination/1.0"
    }

    try:
        response = requests.get(
            url,
            params=params,
            headers=headers,
            timeout=15
        )

        response.raise_for_status()

        data = response.json()

        photos = []

        pages = data.get("query", {}).get("pages", {})

        for page in pages.values():

            image_info = page.get("imageinfo", [{}])[0]
            metadata = image_info.get("extmetadata", {})

            photos.append({
                "url": image_info.get(
                    "thumburl",
                    image_info.get("url", "")
                ),
                "title": page.get("title", "").replace("File:", ""),
                "license": metadata.get(
                    "LicenseShortName", {}
                ).get("value", "See source"),
                "artist": metadata.get(
                    "Artist", {}
                ).get("value", "Unknown"),
                "source_url": image_info.get(
                    "descriptionurl", ""
                )
            })

        return photos

    except requests.RequestException as e:

        print("Wikimedia error:", e)

        return []


# -----------------------------------
# ADD PHOTOS TO EACH ITINERARY DAY
# -----------------------------------

def add_photos_to_itinerary(itinerary_html):

    def replace_locations(match):

        paragraph = match.group(1)

        plain_text = re.sub(
            r"<[^>]+>",
            "",
            paragraph
        )

        plain_text = html.unescape(plain_text).strip()

        if not plain_text.lower().startswith("photo locations:"):
            return match.group(0)

        locations_text = plain_text.split(":", 1)[1]

        locations = [
            place.strip()
            for place in locations_text.split(",")
            if place.strip()
        ]

        photo_html = '<div class="location-photos">'

        for location in locations:

            photos = get_location_photos(location, limit=1)

            for photo in photos:

                if not photo["url"]:
                    continue

                photo_url = html.escape(
                    photo["url"], quote=True
                )

                photo_title = html.escape(
                    photo["title"]
                )

                license_name = html.escape(
                    re.sub(r"<[^>]+>", "", photo["license"])
                )

                artist = html.escape(
                    re.sub(r"<[^>]+>", "", photo["artist"])
                )

                source_url = html.escape(
                    photo["source_url"], quote=True
                )

                photo_html += f"""
                <div class="location-photo">

                    <img
                        src="{photo_url}"
                        alt="{photo_title}"
                        loading="lazy"
                    >

                    <p>{photo_title}</p>

                    <small>
                        Photo by {artist} |
                        {license_name} |
                        <a href="{source_url}"
                           target="_blank"
                           rel="noopener noreferrer">
                           Wikimedia Commons
                        </a>
                    </small>

                </div>
                """

        photo_html += "</div>"

        return photo_html

    return re.sub(
        r"<p>(.*?)</p>",
        replace_locations,
        itinerary_html,
        flags=re.IGNORECASE | re.DOTALL
    )


# -----------------------------------
# GENERATE TRAVEL ITINERARY
# -----------------------------------

def plan_trip(request):

    if request.method == "POST":

        form = TripForm(request.POST)

        if form.is_valid():

            trip = form.save()

            try:

                client = genai.Client(
                    api_key=os.getenv("GEMINI_API_KEY")
                )

                prompt = f"""
                Create a detailed travel itinerary.

                Destination: {trip.destination}
                Start Date: {trip.start_date}
                End Date: {trip.end_date}
                Budget: {trip.budget}
                Travellers: {trip.travellers}

                Include daily activities, places to visit,
                food suggestions and estimated expenses.

                Keep the itinerary within the given budget.

                Use clear Markdown headings for the trip overview,
                budget breakdown, and each day.

                Use bullet points for activities and bold text
                for Morning, Afternoon and Evening.
                

                
                """

                response = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=prompt
                )

                # Convert Markdown into HTML

                itinerary_html = markdown.markdown(
                    response.text,
                    extensions=["extra"]
                )

                # Clean generated HTML

                itinerary_html = bleach.clean(
                    itinerary_html,
                    tags=[
                        "h1", "h2", "h3", "h4",
                        "p", "ul", "ol", "li",
                        "strong", "em", "hr", "br"
                    ],
                    attributes={},
                    strip=True
                )

            

                

                return render(
                    request,
                    "plan/itinerary.html",
                    {
                        "trip": trip,
                        "itinerary": itinerary_html
                    }
                )

            except errors.ServerError:

                return render(
                    request,
                    "plan/trip_form.html",
                    {
                        "form": form,
                        "error": "Gemini is currently busy. Please try again in a few minutes."
                    }
                )

            except Exception as e:

                print("Error:", e)

                return render(
                    request,
                    "plan/trip_form.html",
                    {
                        "form": form,
                        "error": "Something went wrong. Please try again."
                    }
                )

    else:

        form = TripForm(
            initial={
                "destination": request.GET.get(
                    "destination", ""
                )
            }
        )

    return render(
        request,
        "plan/trip_form.html",
        {
            "form": form
        }
    )


# -----------------------------------
# SUCCESS PAGE
# -----------------------------------

def trip_success(request):

    return render(request, "plan/success.html")
