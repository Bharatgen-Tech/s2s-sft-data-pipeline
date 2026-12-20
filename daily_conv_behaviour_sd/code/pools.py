"""Pools for Indianising Behavior-SD: names by gender x region, cities, Western-item swaps, backchannels by job, limits."""
NAMES = {  # region: (female, male)
 "North": ("Aarti Anjali Bhavna Deepika Divya Garima Isha Jyoti Kavita Komal Kritika Megha Muskan Neha Nidhi Pallavi Pooja Preeti Radhika Ritu Sakshi Shivani Simran Sonam Swati Tanvi Vandana Shruti Ishita Mansi",
           "Abhishek Aditya Akash Aman Ankit Anuj Ashish Deepak Gaurav Harsh Karan Kunal Manish Mohit Nikhil Pankaj Prateek Rajat Rohit Sachin Saurabh Shubham Sumit Tarun Varun Vikas Vivek Yash Ayush Naveen"),
 "Punjabi/Sikh": ("Harleen Jasleen Gurpreet Manpreet Navneet Simranjeet Kirandeep Amrit Harpreet Rupinder Parminder Japneet",
                  "Harjeet Gurpreet Jaspreet Manjot Arshdeep Harman Navjot Sukhwinder Inderjeet Karanveer Amandeep Taranjeet"),
 "Gujarati/Marathi": ("Hetal Khushbu Nirali Riddhi Krupa Dhara Foram Mitali Ketaki Sayali Gauri Rutuja Aditi Madhura Shraddha Mrunal Tejal Prajakta",
                      "Hardik Jignesh Parth Chirag Dhaval Nirav Kaushal Tejas Omkar Siddharth Aniket Chinmay Sagar Prasad Mihir Nachiket Rushikesh Vinayak"),
 "Bengali/Odia/East": ("Anwesha Debjani Ishani Moumita Oindrila Paromita Rituparna Sohini Tanushree Arpita Payel Sreeja Sanchita Lipika Smruti",
                       "Arnab Debashish Indranil Kaushik Partha Rajarshi Saikat Soumya Subhajit Tanmay Anirban Sourav Biswajit Pritam Abhijit"),
 "Tamil": ("Aishwarya Bhuvana Deepa Gayathri Janani Kavya Lakshmi Meenakshi Nandhini Priyanka Revathi Sangeetha Sowmya Vaishnavi Harini",
           "Aravind Balaji Dinesh Ganesh Hari Karthik Muthu Prakash Ramesh Saravanan Senthil Surya Vignesh Vijay Ashwin"),
 "Telugu/Kannada": ("Sravani Lavanya Bhavya Keerthana Mounika Sahithi Sindhu Swathi Spandana Pavithra Chaitra Rakshitha Shwetha Navya Deepthi",
                    "Srikanth Venkat Naveen Chaitanya Sai Teja Ravi Mahesh Kiran Pradeep Nagaraj Manjunath Darshan Shashank Vamsi"),
 "Malayali": ("Anjana Athira Devika Gopika Lekshmi Neethu Reshma Sreelakshmi Aswathy Nimisha",
              "Abhilash Anoop Jithin Midhun Nithin Rahul Sreejith Vishnu Arjun Akhil"),
 "Muslim": ("Ayesha Fatima Zoya Sana Mehreen Nazia Rukhsar Shabana Tabassum Zainab Afreen Iqra Heena Nusrat Samreen",
            "Aamir Faizan Imran Irfan Junaid Kabir Mohsin Nadeem Rizwan Salman Shoaib Tariq Zaid Arif Farhan"),
 "Christian/Goan": ("Ancy Beena Clara Diana Jenifer Merlin Rosemary Shirley Sneha Teresa Agnes Leena",
                    "Allen Clinton Dennis Elvis Godwin Joel Melvin Nelson Royston Shawn Wilson Jerome"),
 "Northeast": ("Bidisha Chingkheinganbi Lalremruati Nilakshi Pinky Rinku Tenzin Mridusmita Bornali Sangeeta",
               "Bhaskar Dhruba Lalhmangaiha Pranjal Rinchen Thoiba Tenzing Nabajit Kalyan Hemanta"),
}
NAMES = {r: (f.split(), m.split()) for r, (f, m) in NAMES.items()}
REGION_W = {"North": 22, "Punjabi/Sikh": 6, "Gujarati/Marathi": 14, "Bengali/Odia/East": 10, "Tamil": 10, "Telugu/Kannada": 10, "Malayali": 5, "Muslim": 14, "Christian/Goan": 5, "Northeast": 4}
REGION_CITIES = {
 "North": "Delhi Noida Gurugram Lucknow Kanpur Jaipur Chandigarh Dehradun Varanasi Agra Indore Bhopal Patna Meerut",
 "Punjabi/Sikh": "Amritsar Ludhiana Chandigarh Jalandhar Patiala Delhi",
 "Gujarati/Marathi": "Ahmedabad Surat Vadodara Rajkot Mumbai Pune Nagpur Nashik Thane Aurangabad",
 "Bengali/Odia/East": "Kolkata Bhubaneswar Cuttack Durgapur Siliguri Ranchi Jamshedpur",
 "Tamil": "Chennai Coimbatore Madurai Tiruchirappalli Salem Pondicherry",
 "Telugu/Kannada": "Hyderabad Vijayawada Visakhapatnam Warangal Bengaluru Mysuru Mangaluru Hubballi",
 "Malayali": "Kochi Thiruvananthapuram Kozhikode Thrissur Kottayam",
 "Muslim": "Hyderabad Lucknow Bhopal Mumbai Aligarh Srinagar Kozhikode Delhi",
 "Christian/Goan": "Goa Panaji Margao Mangaluru Kochi Mumbai Shillong",
 "Northeast": "Guwahati Shillong Imphal Aizawl Gangtok Dibrugarh",
}
REGION_CITIES = {r: c.split() for r, c in REGION_CITIES.items()}
# trips / places abroad Indians commonly talk about
FOREIGN = ["Dubai", "Singapore", "Bangkok", "Bali", "London", "the Maldives", "Kathmandu", "Thailand", "Sri Lanka"]
TRIPS = "Manali Shimla Rishikesh Goa Ooty Munnar Coorg Udaipur Darjeeling Leh Kasol Pondicherry Hampi Andaman Gokarna Mahabaleshwar Lonavala Nainital Jaisalmer Alleppey".split()
# Western items NER misses -> Indian options (regex on the English text)
SWAPS = {
 r"thanksgiving": ["Diwali", "Pongal", "Onam", "Eid", "a family get-together"],
 r"christmas": ["Christmas", "Diwali", "the winter holidays"],
 r"halloween": ["Holi", "a college fest", "a theme party"],
 r"easter": ["Holi", "Ugadi", "Baisakhi"],
 r"fourth of july|independence day": ["Independence Day", "Republic Day"],
 r"new year'?s": ["New Year's", "Gudi Padwa", "Pohela Boishakh"],
 r"prom": ["the college farewell", "the annual day function", "the freshers' party"],
 r"baseball|softball": ["cricket", "kabaddi"],
 r"football|soccer": ["football", "cricket", "kabaddi"],
 r"basketball|hockey|volleyball": ["badminton", "cricket", "basketball", "table tennis"],
 r"golf|lacrosse": ["badminton", "squash", "cricket"],
 r"ski(ing)?|snowboard\w*": ["trekking", "paragliding", "river rafting"],
 r"barbecue|bbq|cookout": ["a terrace party", "a picnic", "a get-together with snacks"],
 r"hot ?dogs?|hamburgers?|burgers?": ["vada pav", "samosas", "pav bhaji", "rolls"],
 r"pancakes?|waffles?": ["parathas", "dosas", "poha", "upma"],
 r"pizza": ["pizza", "biryani", "momos"],
 r"cookies?|cupcakes?|brownies": ["laddoos", "cake", "gulab jamuns", "barfi"],
 r"cereal|bagels?|muffins?": ["poha", "idli", "toast", "parathas"],
 r"coffee shop|caf[eé]|starbucks|diner": ["a chai tapri", "a café", "a darshini", "a dhaba"],
 r"steak|turkey|ham": ["paneer tikka", "chicken curry", "biryani"],
 r"dollars?|bucks": ["rupees"],
 r"high school": ["school", "junior college"],
 r"freshman|sophomore|junior year|senior year": ["first year", "second year", "final year"],
 r"fraternity|sorority|dorm": ["hostel"],
 r"mall": ["the mall", "the market", "the bazaar"],
 r"walmart|target|costco": ["DMart", "Big Bazaar", "Reliance Fresh"],
 r"church": ["church", "temple", "gurudwara", "mosque"],
 r"county|state fair": ["district", "mela"],
 r"miles?": ["kilometres"],
 r"snow(ed|ing|storm)?": ["rain", "monsoon", "fog"],
 r"camping": ["camping", "a trek"],
 r"road trip": ["road trip", "bike trip"],
 r"subway": ["metro", "local train"],
 r"lawn|backyard|yard": ["terrace", "balcony", "garden"],
}
US_PLACES = set("america usa us united states new york california texas florida chicago boston seattle colorado los angeles san francisco miami vegas las vegas hawaii alaska washington ohio georgia arizona michigan oregon nevada utah canada mexico".split())
# backchannel jobs: original text -> job
JOB_OF = {
 "agree": "yeah right okay ok mhm mm-hmm uh-huh sure absolutely exactly definitely totally yep yes alright true correct gotcha".split(),
 "interest": "really oh hmm? yeah? oh? seriously huh".split(),
 "admire": "great nice wow cool awesome amazing interesting perfect wonderful good".split(),
 "sympathy": "no aw sorry yikes ouch damn".split(),
}
BC = {  # job: (pure English options with weights, extra Indian options with weights)
 "agree": ([("Hmm.", 16), ("Right.", 14), ("Okay.", 12), ("Mhm.", 12), ("Yeah.", 12), ("Correct.", 4), ("Sure.", 4), ("Exactly.", 3), ("Yes, yes.", 3)],
           [("Haan.", 10), ("Achha.", 6), ("Haan haan.", 3), ("Theek hai.", 2)]),
 "interest": ([("Oh, really?", 18), ("Really?", 14), ("Is it?", 16), ("Oh?", 8), ("Hmm?", 8), ("Oh, okay.", 8), ("Seriously?", 5)],
              [("Achha?", 10), ("Sach mein?", 4), ("Arre!", 3)]),
 "admire": ([("Nice!", 14), ("Wow.", 12), ("Oh, nice.", 12), ("Great!", 10), ("Superb!", 8), ("Too good!", 6), ("Very nice.", 8), ("Awesome!", 6)],
            [("Arre wah!", 4), ("Mast!", 3), ("Badhiya!", 3)]),
 "sympathy": ([("Oh no.", 30), ("Oh God.", 15), ("Oh ho.", 12), ("That's bad.", 8)], [("Arre.", 10), ("Uff.", 8), ("Arre yaar.", 3)]),
 "laugh": ([("Haha.", 1)], []),
}
CODE_SWITCH = ["Pure English", "English with Indian terms"]
HINDI_SENTENCE_WORDS = set("hai hain hoon tha thi the_ kya kar karo karna karenge mujhe tum tujhe tumhe mera meri mere tera teri kaise kyun kyon nahi nahin bahut yeh woh aur bhi koi sab mein lagta samajh baare chahiye raha rahi rahe gaya gayi humko apna apni kuch abhi phir sirf toh".split()) - {"the_"}
DISCOURSE = set("arre yaar achha acha accha haan na matlab chalo ekdum bas ji wah bhai bilkul".split())
LIMITS = dict(yaar_max=2, discourse_turn_share=0.34, same_backchannel_max=3)
# known places: a GPE/LOC tag outside this list is usually an unusual first name the tagger got wrong
WORLD = set(x.strip().lower() for x in """afghanistan,africa,alaska,amsterdam,arizona,asia,australia,austria,bahamas,bali,bangkok,barcelona,beijing,belgium,berlin,boston,brazil,california,canada,caribbean,chicago,china,colorado,cuba,denmark,dubai,egypt,england,europe,florida,france,georgia,germany,greece,hawaii,hollywood,hong kong,india,indonesia,ireland,israel,italy,jamaica,japan,kenya,korea,las vegas,london,los angeles,madrid,malaysia,mexico,miami,michigan,milan,moscow,nepal,netherlands,nevada,new jersey,new york,new zealand,nigeria,norway,ohio,oregon,paris,peru,philippines,portugal,rome,russia,san francisco,scotland,seattle,singapore,spain,sweden,switzerland,sydney,texas,thailand,tokyo,toronto,turkey,usa,america,united states,utah,venice,vienna,vietnam,washington,europe,the us,u.s.,uk,the uk""".split(","))
# everyday Indian details: 1-2 planned per dialogue, worked in only where they fit
LOCAL = ["an auto-rickshaw ride", "the metro", "the local train", "a housing society or colony", "a tiffin from home", "a Swiggy or Zomato order", "paying by UPI",
         "a power cut", "the monsoon rain", "exam season", "the office cab", "the kirana shop downstairs", "the building terrace", "a neighbour aunty", "tuition class",
         "a PG or hostel room", "a joint family at home", "a scooter or bike", "a train journey", "the evening walk in the park", "a chaat stall", "filter coffee",
         "the WhatsApp family group", "a cousin's function", "a long weekend trip", "the gym near home", "a startup office", "a government office queue",
         "a temple, gurudwara, church or mosque visit", "a street market", "an IPL match on TV", "a college canteen", "the traffic jam", "a fruit and vegetable vendor"]
MAX_SOURCE_OVERLAP = 0.6   # 3-gram Jaccard with the English source; above this the rewrite is close to a name swap
